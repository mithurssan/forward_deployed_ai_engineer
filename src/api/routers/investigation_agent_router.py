import logging
import re
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Header

from src.domain.errors import (
    InvalidTransition,
    ForbiddenRole,
    ComplaintNotFound,
)
from src.agents.recommendation_review_policy import (
    requires_human_review,
)

from src.agents.investigation_agent_runtime import (
    get_initialized_recommendation_review_graph,
)
from src.data.database_manager import DatabaseManager
from src.services.approval_service import ApprovalService
from langchain_google_genai.chat_models import (
    GoogleRateLimitError,
)
from langgraph.types import Command
from pydantic import BaseModel, Field

from src.agents.investigation_agent_runtime import (
    get_initialized_investigation_agent,
    get_initialized_investigation_formatter,
    get_initialized_reviewer_agent,
)
from src.agents.investigation_schemas import (
    InvestigationRecommendation,
)
from src.agents.review_schemas import ReviewResult


logger = logging.getLogger(__name__)
router = APIRouter()


class InvestigationAgentRequest(BaseModel):
    message: str = Field(min_length=1)
    thread_id: UUID | None = None 


class InvestigationAgentResponse(BaseModel):
    thread_id: UUID
    message: str
    workflow_status: Literal[
        "completed",
        "awaiting_human_review",
    ]
    data: Any | None = None
    interrupts: list[Any] | None = None
    approval_request: dict[str, Any] | None = None
    


class HumanReviewRequest(BaseModel):
    thread_id: UUID

    decision: Literal[
        "approve",
        "reject",
    ]

    reviewer_id: str
    reviewer_role: str
    rationale: str = Field(min_length=1)


class HumanReviewResponse(BaseModel):
    workflow_status: Literal[
        "completed",
        "awaiting_human_review",
    ]

    message: str
    data: Any | None = None
    interrupts: list[Any] | None = None


def extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts: list[str] = []

        for block in content:
            if isinstance(block, str):
                text_parts.append(block)

            elif (
                isinstance(block, dict)
                and isinstance(
                    block.get("text"),
                    str,
                )
            ):
                text_parts.append(
                    block["text"]
                )

        return "\n".join(text_parts)

    return str(content)


def normalize_result_prefix(
    message: str,
) -> str:
    """
    Normalize model-generated result prefixes.

    For example:

    INVESTIGATION
    _RESULT:

    becomes:

    INVESTIGATION_RESULT:
    """

    normalized_message = message.strip()

    prefix_patterns = {
        r"^INVESTIGATION\s*_\s*RESULT\s*:": (
            "INVESTIGATION_RESULT:"
        ),
        r"^SIMPLE\s*_\s*LOOKUP\s*_\s*RESULT\s*:": (
            "SIMPLE_LOOKUP_RESULT:"
        ),
        r"^ACTION\s*_\s*REQUEST\s*_\s*RESULT\s*:": (
            "ACTION_REQUEST_RESULT:"
        ),
        r"^CLARIFICATION\s*_\s*REQUIRED\s*:": (
            "CLARIFICATION_REQUIRED:"
        ),
    }

    for pattern, replacement in prefix_patterns.items():
        normalized_message = re.sub(
            pattern=pattern,
            repl=replacement,
            string=normalized_message,
            count=1,
            flags=re.IGNORECASE,
        )

    return normalized_message


async def build_completed_investigation_response(
    final_message: str,
    thread_id: UUID,
    actor_id: str,
    actor_role: str,
) -> InvestigationAgentResponse:
    normalized_message = normalize_result_prefix(
        final_message
    )

    logger.info(
        "Normalized investigation response prefix: %s",
        normalized_message[:50],
    )

    if not normalized_message.startswith(
        "INVESTIGATION_RESULT:"
    ):
        return InvestigationAgentResponse(
            thread_id=thread_id,
            message=normalized_message,
            workflow_status="completed",
            data=None,
            interrupts=None,
        )

    formatter = get_initialized_investigation_formatter()
    reviewer = get_initialized_reviewer_agent()

    logger.info(
        "Formatting completed investigation recommendation."
    )

    recommendation: InvestigationRecommendation = (
        await formatter.format(
            investigation_text=normalized_message,
        )
    )

    logger.info(
        "Running automated reviewer agent."
    )

    review_result: ReviewResult = await reviewer.review(
        recommendation=recommendation,
    )

    print(
    "AUTOMATED REVIEW DECISION:",
    review_result.decision
)

    print(
        "HITL REQUIRED:",
        requires_human_review(
            recommendation,
            review_result,
        )
    )

    logger.info(
        "Automated reviewer completed with decision: %s",
        review_result.decision,
    )
    
    # Determine whether Supervisor review is required.
    if requires_human_review(
        recommendation,
        review_result,
    ):
        review_graph = (
            get_initialized_recommendation_review_graph()
        )

        config = {
            "configurable": {
                "thread_id": str(thread_id),
            }
        }

        review_state = {
            "recommendation": recommendation.model_dump(
                mode="json"
            ),
            "automated_review": review_result.model_dump(
                mode="json"
            ),
            "human_decision": None,
        }

        result = await review_graph.ainvoke(
            review_state,
            config=config,
        )

        interrupts = result.get("__interrupt__", [])

        if not interrupts:
            raise RuntimeError(
                "Recommendation review did not interrupt."
            )
        
        approval_service = ApprovalService(
        DatabaseManager()
    )

        approval_request = (
            approval_service.create_recommendation_review(
                thread_id=str(thread_id),
                recommendation=review_state["recommendation"],
                automated_review=review_state["automated_review"],
                actor_id=actor_id,
                actor_role=actor_role,
            )
        )


        return InvestigationAgentResponse(
            thread_id=thread_id,
            message=(
                "The investigation recommendation "
                "is awaiting Supervisor review."
            ),
            workflow_status="awaiting_human_review",
            data=review_state,
            interrupts=[
                item.value
                for item in interrupts
            ],
            approval_request=approval_request,
        )
    return InvestigationAgentResponse(
        thread_id=thread_id,
        message=normalized_message,
        workflow_status="completed",
        data={
            "recommendation": recommendation.model_dump(
                mode="json"
            ),
            "automated_review": review_result.model_dump(
                mode="json"
            ),
        },
        interrupts=None,
        approval_request=None,
    )

@router.post(
    "/investigations/agent",
    response_model=InvestigationAgentResponse,
)
async def ask_investigation_agent(
    request: InvestigationAgentRequest,
    x_actor_id: str = Header(...),
    x_actor_role: str = Header(...),
    x_actor_type: str = Header(...),
) -> InvestigationAgentResponse:

    if (
        not x_actor_id.strip()
        or x_actor_type != "human"
        or x_actor_role not in {"Analyst", "Supervisor"}
    ):
        raise HTTPException(
            status_code=403,
            detail="FORBIDDEN_ROLE",
        )

    try:
        agent = get_initialized_investigation_agent()

        thread_id = request.thread_id or uuid4()

        config = {
            "configurable": {
                "thread_id": str(thread_id),
            }
        }
        

        result = await agent.ainvoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": (
                            f"Requester context:\n"
                            f"Employee ID: {x_actor_id}\n"
                            f"Employee role: {x_actor_role}\n\n"
                            f"User request:\n"
                            f"{request.message}"
                        ),
                    }
                ]
            },
            config=config,
        )

        interrupts = result.get(
            "__interrupt__",
            [],
        )

        if interrupts:

            interrupt_values = [
                interrupt.value
                for interrupt in interrupts
            ]

            approval_service = ApprovalService(
                DatabaseManager()
            )

            approval_request = (
                approval_service.create_request_from_interrupt(
                    thread_id=str(thread_id),
                    interrupts=interrupt_values,
                    actor_id=x_actor_id,
                    actor_role=x_actor_role,
                )
            )

            return InvestigationAgentResponse(
                thread_id=thread_id,
                message=(
                    "The requested action is awaiting "
                    "human authorization."
                ),
                workflow_status="awaiting_human_review",
                data=None,
                interrupts=interrupt_values,
                approval_request=approval_request,
            )

        messages = result.get(
            "messages",
            [],
        )

        if not messages:
            raise RuntimeError(
                "The investigation agent returned no messages."
            )

        final_message = extract_text(
            messages[-1].content
        )

        return await build_completed_investigation_response(
            final_message=final_message,
            thread_id=thread_id,
            actor_id=x_actor_id,
            actor_role=x_actor_role,
        )

    except ValueError as error:

        if str(error) == "PENDING_APPROVAL_EXISTS":
            raise HTTPException(
                status_code=409,
                detail="PENDING_APPROVAL_EXISTS",
            ) from error

        if str(error) == "FORBIDDEN_ROLE":
            raise HTTPException(
                status_code=403,
                detail="FORBIDDEN_ROLE",
            ) from error

        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    except GoogleRateLimitError as error:
        logger.exception(
            "Google model rate limit reached."
        )

        raise HTTPException(
            status_code=429,
            detail=(
                "The AI model rate limit was reached. "
                "Please try again shortly."
            ),
        ) from error

    except RuntimeError as error:
        logger.exception(
            "Investigation runtime error."
        )

        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error

    except HTTPException:
        raise
    
    except (InvalidTransition, ForbiddenRole, ComplaintNotFound):
        raise

    except Exception as error:
        logger.exception(
            "Failed to process investigation request."
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Failed to process the investigation request: "
                f"{type(error).__name__}: {error}"
            ),
        ) from error


#@router.post(
#    "/investigations/review",
#    response_model=HumanReviewResponse,
#)
async def resume_human_review(
    request: HumanReviewRequest,
) -> HumanReviewResponse:
    try:
        agent = get_initialized_investigation_agent()

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error

    config = {
        "configurable": {
            "thread_id": str(
                request.thread_id
            ),
        },
        "recursion_limit": 15,
    }

    snapshot = await agent.aget_state(
        config
    )

    if not snapshot.values:
        raise HTTPException(
            status_code=404,
            detail=(
                "No investigation workflow was found "
                "for this thread ID."
            ),
        )

    if not snapshot.interrupts:
        raise HTTPException(
            status_code=409,
            detail=(
                "This workflow is not waiting for "
                "human approval or has already "
                "been decided."
            ),
        )

    if request.decision == "approve":
        decision = {
            "type": "approve",
        }

    else:
        decision = {
            "type": "reject",
            "message": request.rationale,
        }

    try:
        result = await agent.ainvoke(
            Command(
                resume={
                    "decisions": [
                        decision
                    ]
                }
            ),
            config=config,
        )

    except Exception as error:
        logger.exception(
            "Failed to resume complaint action."
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Failed to resume complaint action: "
                f"{type(error).__name__}: {error}"
            ),
        ) from error

    interrupts = result.get(
        "__interrupt__",
        (),
    )

    if interrupts:
        return HumanReviewResponse(
            message=(
                "Another protected complaint action "
                "is awaiting human approval."
            ),
            workflow_status=(
                "awaiting_human_review"
            ),
            data=None,
            interrupts=[
                interrupt_item.value
                for interrupt_item in interrupts
            ],
        )

    messages = result.get(
        "messages",
        [],
    )

    if not messages:
        raise HTTPException(
            status_code=502,
            detail=(
                "The resumed workflow returned "
                "no messages."
            ),
        )

    final_message = normalize_result_prefix(
        extract_text(
            messages[-1].content
        )
    )

    return HumanReviewResponse(
        message=final_message,
        workflow_status="completed",
        data={
            "human_review": {
                "reviewer_id": request.reviewer_id,
                "reviewer_role": request.reviewer_role,
                "decision": request.decision,
                "rationale": request.rationale,
            }
        },
        interrupts=None,
    )

async def verify_pending_workflow(thread_id: str):

    agent = get_initialized_investigation_agent()

    config = {
        "configurable": {
            "thread_id": thread_id,
        },
        "recursion_limit": 15,
    }

    snapshot = await agent.aget_state(config)

    if not snapshot.values:
        raise ValueError("WORKFLOW_NOT_FOUND")

    if not snapshot.interrupts:
        raise ValueError("WORKFLOW_NOT_INTERRUPTED")

    return {
        "agent": agent,
        "config": config,
        "snapshot": snapshot,
    }