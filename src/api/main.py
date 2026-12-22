from contextlib import asynccontextmanager
from fastapi import FastAPI
from contextlib import AsyncExitStack

from src.agents.checkpointer import (
    create_persistent_checkpointer,
)


from src.api.routers.health import router as health_router
from src.api.routers.customers import router as customers_router
from src.api.routers.complaints import router as complaints_router
from src.api.routers.complaint_agent_router import router as complaint_agent_router
from src.api.routers.policy_agent_router import router as policy_agent_router
from src.api.routers.investigation_agent_router import router as investigation_agent_router
from src.api.routers.approval_router import router as approval_router



from src.api.error_handlers import (
    domain_error_handler,
    unexpected_error_handler,
)
from src.api.middleware import request_middleware

from src.domain.errors import (
    CustomerNotFound,
    ComplaintNotFound,
    InvalidTransition,
    ApprovalRequired,
    ValidationError,
    ForbiddenRole,
    DependencyUnavailable,
)

from src.app.models.complaint import Complaint
from src.app.models.employee import Employee
from src.app.models.audit_log import AuditLog
from src.app.models.review_request import ReviewRequest
from src.app.models.review_decision import ReviewDecision
from src.app.models.fee import Fee
from src.app.models.transaction import Transaction

from src.data.database_manager import DatabaseManager
from src.app.models.base import Base
import logging

from src.agents.complaint_agent_runtime import (
    initialize_complaint_agent,
)
from src.agents.policy_agent_runtime import (
    initialize_policy_agent,
)
from src.agents.investigation_agent_runtime import (
    initialize_investigation_agent,
)


logging.basicConfig(level=logging.INFO)

db = DatabaseManager()

@asynccontextmanager
async def lifespan(app: FastAPI):

    Base.metadata.create_all(bind=db.engine)

    async with AsyncExitStack() as stack:

        investigation_checkpointer = await stack.enter_async_context(
            create_persistent_checkpointer(
                "investigation_checkpoints.sqlite"
            )
        )

        approval_checkpointer = await stack.enter_async_context(
            create_persistent_checkpointer(
                "approval_checkpoints.sqlite"
            )
        )

        await investigation_checkpointer.setup()
        await approval_checkpointer.setup()

        await initialize_complaint_agent()
        await initialize_policy_agent()

        await initialize_investigation_agent(
            investigation_checkpointer=investigation_checkpointer,
            approval_checkpointer=approval_checkpointer,
        )

        from src.agents.investigation_agent_runtime import (
            get_initialized_recommendation_review_graph,
        )

        graph = get_initialized_recommendation_review_graph()

        snapshot = await graph.aget_state({
            "configurable": {
                "thread_id": "YOUR_SAVED_THREAD_ID"
            }
        })

        print("Checkpoint exists:", bool(snapshot.values))
        print("Interrupted:", bool(snapshot.interrupts))

        yield

app = FastAPI(
    title="Complaints API",
    lifespan=lifespan,
)


app.middleware("http")(request_middleware)


for error_type in (
    CustomerNotFound,
    ComplaintNotFound,
    InvalidTransition,
    ApprovalRequired,
    ValidationError,
    ForbiddenRole,
    DependencyUnavailable,
):
    app.add_exception_handler(
        error_type,
        domain_error_handler,
    )


app.add_exception_handler(
    Exception,
    unexpected_error_handler,
)


app.include_router(health_router)
app.include_router(customers_router)
app.include_router(complaints_router)
app.include_router(complaint_agent_router)
app.include_router(policy_agent_router)
app.include_router(investigation_agent_router)
app.include_router(approval_router)