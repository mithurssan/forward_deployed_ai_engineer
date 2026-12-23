from fastapi import APIRouter, Header, HTTPException

from src.api.schemas import ApprovalDecisionRequest
from src.data.database_manager import DatabaseManager
from src.services.approval_service import ApprovalService
from src.services.approval_execution_service import ApprovalExecutionService
from src.services.recommendation_review_execution_service import (
    RecommendationReviewExecutionService,
)
from sqlalchemy import select
from fastapi.encoders import jsonable_encoder

from src.app.models.review_request import ReviewRequest
from src.app.models.review_decision import ReviewDecision
from src.app.models.audit_log import AuditLog

from src.services.complaint_service import ComplaintService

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

@router.get("/complaints/{complaint_id}/timeline")
def get_complaint_timeline(
    complaint_id: str,
    x_actor_id: str = Header(...),
    x_actor_role: str = Header(...),
    x_actor_type: str = Header(...),
):
    if (
        not x_actor_id.strip()
        or x_actor_type != "human"
        or x_actor_role not in {"Analyst", "Supervisor"}
    ):
        raise HTTPException(
            status_code=403,
            detail="FORBIDDEN_ROLE",
        )

    complaint_service = ComplaintService(
        approval_service.db
    )

    complaint = complaint_service.get_complaint(
        complaint_id
    )

    events = []

    # Complaint status history
    for item in complaint.get("history", []):
        events.append({
            "event_type": "STATUS_CHANGE",
            "occurred_at": item["changed_at"],
            "performed_by": item["changed_by"],
            "description": (
                f"{item['old_status'] or '(new complaint)'} "
                f"→ {item['new_status']}"
            ),
            "source_id": (
                f"HISTORY-{item['history_id']}"
            ),
            "details": item.get("comments"),
        })

    # Only Supervisors see approval events.
    if x_actor_role == "Supervisor":

        with approval_service.db.transaction() as session:

            requests = session.scalars(
                select(ReviewRequest)
                .where(
                    ReviewRequest.complaint_id == complaint_id
                )
            ).all()

            for request in requests:

                events.append({
                    "event_type": "APPROVAL_REQUEST",
                    "occurred_at": request.requested_at,
                    "performed_by": (
                        None
                    ),
                    "description": (
                        f"Approval requested: "
                        f"{request.proposed_action}"
                    ),
                    "source_id": request.review_request_id,
                    "details": (
                        f"Level: {request.approval_level}, "
                        f"Required approvals: "
                        f"{request.required_approvals}"
                    ),
                })

                decisions = session.scalars(
                    select(ReviewDecision)
                    .where(
                        ReviewDecision.review_request_id
                        == request.review_request_id
                    )
                ).all()

                for decision in decisions:

                    audit = (
                        session.get(
                            AuditLog,
                            decision.audit_id
                        )
                        if decision.audit_id is not None
                        else None
                    )

                    events.append({
                        "event_type": "APPROVAL_DECISION",
                        "occurred_at": (
                            audit.event_timestamp
                            if audit is not None
                            else decision.decision_date
                        ),
                        "performed_by": decision.performed_by,
                        "description": (
                            f"Recommendation {decision.decision}"
                        ),
                        "source_id": (
                            f"AUD-{decision.audit_id:06d}"
                            if decision.audit_id is not None
                            else decision.decision_id
                        ),
                        "details": decision.decision_reason,
                    })

    events.sort(
        key=lambda item: str(item["occurred_at"] or "")
    )

    return jsonable_encoder({
        "complaint_id": complaint_id,
        "items": events,
    })