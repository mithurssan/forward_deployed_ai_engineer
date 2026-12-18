import logging

from langgraph.types import Command

from src.data.database_manager import DatabaseManager

from src.services.approval_service import ApprovalService

from src.agents.investigation_agent_runtime import (
    get_initialized_recommendation_review_graph,
)


logger = logging.getLogger(__name__)


class RecommendationReviewExecutionService:

    def __init__(self):
        self.approval_service = ApprovalService(
            DatabaseManager()
        )

    async def execute_review(
        self,
        review_request_id: str,
    ):
        # Verify the recorded authorization.
        authorization = (
            self.approval_service.get_execution_authorization(
                review_request_id,
                require_claimed=False,
            )
        )

        if authorization["proposed_action"] != "recommendation_review":
            raise ValueError("UNSUPPORTED_ACTION")

        graph = get_initialized_recommendation_review_graph()

        config = {
            "configurable": {
                "thread_id": authorization["thread_id"],
            }
        }

        # Verify the paused review checkpoint.
        snapshot = await graph.aget_state(config)

        if not snapshot.values:
            raise ValueError("WORKFLOW_NOT_FOUND")

        if len(snapshot.interrupts) != 1:
            raise ValueError("WORKFLOW_NOT_INTERRUPTED")

        interrupt_value = snapshot.interrupts[0].value

        if interrupt_value.get("type") != "recommendation_review":
            raise ValueError("INVALID_INTERRUPT_TYPE")

        # Verify that the checkpoint matches the saved request.
        evidence = authorization["evidence"]

        if (
            interrupt_value.get("recommendation")
            != evidence.get("recommendation")
            or interrupt_value.get("automated_review")
            != evidence.get("automated_review")
        ):
            raise ValueError("RECOMMENDATION_MISMATCH")

        # Claim execution once.
        self.approval_service.claim_execution(
            review_request_id
        )

        try:
            # Resume using the recorded Supervisor decision.
            result = await graph.ainvoke(
                Command(
                    resume={
                        "decision": authorization["decision"],
                        "review_request_id": review_request_id,
                    }
                ),
                config=config,
            )

            if result.get("__interrupt__"):
                execution_status = "UNKNOWN"

            elif result.get("human_decision", {}).get(
                "decision"
            ) == authorization["decision"]:
                execution_status = "COMPLETED"

            else:
                execution_status = "UNKNOWN"

        except Exception:
            logger.exception(
                "Recommendation review resume failed."
            )

            self.approval_service.set_execution_status(
                review_request_id,
                "UNKNOWN",
            )

            raise

        self.approval_service.set_execution_status(
            review_request_id,
            execution_status,
        )

        return {
            "review_request_id": review_request_id,
            "decision": authorization["decision"],
            "execution_status": execution_status,
            "message": (
                "Recommendation review completed."
                if execution_status == "COMPLETED"
                else "Recommendation review requires verification."
            ),
        }