from fastapi import APIRouter, Header, HTTPException

from src.api.schemas import ApprovalDecisionRequest
from src.data.database_manager import DatabaseManager
from src.services.approval_service import ApprovalService
from src.services.approval_execution_service import ApprovalExecutionService
from src.services.recommendation_review_execution_service import (
    RecommendationReviewExecutionService,
)

router = APIRouter()

approval_service = ApprovalService(DatabaseManager())


@router.get("/approval-requests")
def get_pending_approvals(
    x_actor_role: str = Header(...),
):
    if x_actor_role != "Supervisor":
        raise HTTPException(
            status_code=403,
            detail="FORBIDDEN_ROLE",
        )

    return approval_service.get_pending_requests()


@router.get("/approval-requests/{review_request_id}")
def get_approval_request(
    review_request_id: str,
    x_actor_role: str = Header(...),
):
    if x_actor_role not in {"Analyst", "Supervisor"}:
        raise HTTPException(
            status_code=403,
            detail="FORBIDDEN_ROLE",
        )

    result = approval_service.get_request(
        review_request_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="NOT_FOUND",
        )

    return result

@router.post(
    "/approval-requests/{review_request_id}/decisions",
    status_code=201,
)
async def submit_approval_decision(
    review_request_id: str,
    request: ApprovalDecisionRequest,
    x_actor_id: str = Header(...),
    x_actor_role: str = Header(...),
    x_actor_type: str = Header(...),
):

    # Validate the selected actor.
    if (
        not x_actor_id.strip()
        or x_actor_type != "human"
        or x_actor_role != "Supervisor"
    ):
        raise HTTPException(
            status_code=403,
            detail="FORBIDDEN_ROLE",
        )

    # Evidence confirmation is mandatory.
    if not request.confirmed:
        raise HTTPException(
            status_code=422,
            detail="EVIDENCE_NOT_CONFIRMED",
        )

    # Validate the trimmed reason.
    reason = request.reason.strip()

    if not 10 <= len(reason) <= 1000:
        raise HTTPException(
            status_code=422,
            detail="INVALID_REASON",
        )

    try:

        result = approval_service.submit_decision(
            review_request_id=review_request_id,
            decision=request.decision,
            reason=reason,
            actor_id=x_actor_id,
            actor_role=x_actor_role,
        )

        if result["ready_to_resume"]:

            if result["proposed_action"] == "recommendation_review":

                execution_service = RecommendationReviewExecutionService()

                execution_result = await execution_service.execute_review(
                    review_request_id
                )

            elif result["proposed_action"] == "change_complaint_status":

                execution_service = ApprovalExecutionService()

                execution_result = await execution_service.execute_approval(
                    review_request_id
                )

            else:
                raise ValueError("UNSUPPORTED_ACTION")

            result["execution"] = execution_result

        return result

    except ValueError as error:

        code = str(error)

        if code == "FORBIDDEN_ROLE":
            status_code = 403

        elif code == "NOT_FOUND":
            status_code = 404

        elif code in {
            "ALREADY_DECIDED",
            "SECOND_SUPERVISOR",
        }:
            status_code = 409

        elif code in {
            "INVALID_DECISION",
            "INVALID_REASON",
            "INVALID_APPROVAL_CONFIGURATION",
        }:
            status_code = 422

        else:
            raise

        raise HTTPException(
            status_code=status_code,
            detail=code,
        ) from error