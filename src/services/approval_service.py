import json
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import update

from src.data.audit_log_repository import AuditLogRepository
from src.app.models.employee import Employee

from src.app.models.review_request import ReviewRequest
from src.app.models.review_decision import ReviewDecision
from src.services.complaint_service import ComplaintService
from src.domain.models import Role

from src.data.review_request_repository import (
    ReviewRequestRepository,
)

from src.data.review_decision_repository import (
    ReviewDecisionRepository,
)


class ApprovalService:

    def __init__(self, db):
        self.db = db

    def get_pending_requests(self):

        with self.db.transaction() as session:

            requests_repo = ReviewRequestRepository(session)
            decisions_repo = ReviewDecisionRepository(session)

            requests = requests_repo.get_pending()

            results = []

            for request in requests:

                decisions = decisions_repo.get_for_request(
                    request.review_request_id
                )

                approvals = sum(
                    1
                    for decision in decisions
                    if decision.decision == "APPROVED"
                )

                results.append({
                    "review_request_id": request.review_request_id,
                    "complaint_id": request.complaint_id,
                    "status": request.status,
                    "approval_level": request.approval_level,
                    "amount_cad": request.amount_cad,
                    "required_approvals": request.required_approvals,
                    "current_approvals": approvals,
                    "requested_at": request.requested_at,
                })

            return {
                "items": results,
                "total": len(results),
            }

    def get_request(self, review_request_id: str):

        with self.db.transaction() as session:

            requests_repo = ReviewRequestRepository(session)
            decisions_repo = ReviewDecisionRepository(session)

            request = requests_repo.get_by_id(
                review_request_id
            )

            if request is None or request.thread_id is None:
                return None

            decisions = decisions_repo.get_for_request(
                review_request_id
            )

            evidence = (
                json.loads(request.evidence)
                if request.evidence
                else []
            )

            return {
                "review_request_id": request.review_request_id,
                "complaint_id": request.complaint_id,
                "thread_id": request.thread_id,
                "status": request.status,
                "proposed_action": request.proposed_action,
                "amount_cad": request.amount_cad,
                "approval_level": request.approval_level,
                "required_approvals": request.required_approvals,
                "evidence": evidence,
                "requested_at": request.requested_at,
                "decisions": [
                    {
                        "decision_id": decision.decision_id,
                        "decision": decision.decision,
                        "decision_reason": decision.decision_reason,
                        "decision_date": decision.decision_date,
                        "performed_by": decision.performed_by,
                        "audit_id": decision.audit_id,
                    }
                    for decision in decisions
                ],
            }

    def create_request_from_interrupt(
        self,
        thread_id: str,
        interrupts: list,
        actor_id: str,
        actor_role: str,
    ):
        if not actor_id:
            raise ValueError("An actor ID is required.")

        if actor_role not in {
            Role.ANALYST.value,
            Role.SUPERVISOR.value,
        }:
            raise ValueError("FORBIDDEN_ROLE")

        if len(interrupts) != 1:
            raise ValueError(
                "Expected exactly one interrupt."
            )

        interrupt = interrupts[0]

        action_requests = interrupt.get(
            "action_requests",
            [],
        )

        if len(action_requests) != 1:
            raise ValueError(
                "Expected exactly one action request."
            )

        action = action_requests[0]

        action_name = action.get("name")
        args = action.get("args", {})

        if action_name != "change_complaint_status":
            raise ValueError(
                f"Unsupported approval action: {action_name}"
            )

        complaint_id = args.get("complaint_id")
        target_status = args.get("target_status")
        reason = args.get("reason")

        if not all([
            complaint_id,
            target_status,
            reason,
        ]):
            raise ValueError(
                "Incomplete complaint status change request."
            )

        if args.get("role") != actor_role:
            raise ValueError(
                "Requested role does not match the selected actor."
            )

        if args.get("actor_id") not in (None, actor_id):
            raise ValueError(
                "Requested actor ID does not match the selected actor."
            )

        # Validate the proposed status transition.
        complaint_service = ComplaintService(self.db)

        complaint_service.validate_status_change(
            complaint_id=complaint_id,
            target_status=target_status,
            role=actor_role,
        )

        with self.db.transaction() as session:

            requests_repo = ReviewRequestRepository(session)

            existing = requests_repo.get_pending_for_complaint(
                complaint_id
            )

            if existing is not None:
                if existing.thread_id != str(thread_id):
                    raise ValueError(
                        "PENDING_APPROVAL_EXISTS"
                    )

                return {
                    "review_request_id": existing.review_request_id,
                    "complaint_id": existing.complaint_id,
                    "status": existing.status,
                    "approval_level": existing.approval_level,
                    "required_approvals": existing.required_approvals,
                }

            review_request_id = (
                f"APR-{uuid4().hex[:12].upper()}"
            )

            review_request = ReviewRequest(
                review_request_id=review_request_id,
                complaint_id=complaint_id,
                recommendation_id=None,
                reviewer_id=None,
                requested_at=datetime.now(timezone.utc),
                status="PENDING",
                execution_status="NOT_STARTED",
                thread_id=str(thread_id),
                proposed_action=action_name,
                amount_cad=None,
                approval_level="SUPERVISOR",
                required_approvals=1,
                evidence=json.dumps({
                    "action_args": args,
                    "requested_by": actor_id,
                    "requested_role": actor_role,
                    "description": action.get(
                        "description"
                    ),
                }),
            )

            requests_repo.add(review_request)

            return {
                "review_request_id": review_request_id,
                "complaint_id": complaint_id,
                "status": "PENDING",
                "approval_level": "SUPERVISOR",
                "required_approvals": 1,
            }

    def submit_decision(
        self,
        review_request_id: str,
        decision: str,
        reason: str,
        actor_id: str,
        actor_role: str,
    ):
        if actor_role != "Supervisor":
            raise ValueError("FORBIDDEN_ROLE")

        if decision not in {"approve", "reject"}:
            raise ValueError("INVALID_DECISION")

        reason = reason.strip()

        if not 10 <= len(reason) <= 1000:
            raise ValueError("INVALID_REASON")

        with self.db.transaction() as session:

            requests_repo = ReviewRequestRepository(session)
            decisions_repo = ReviewDecisionRepository(session)
            audit_repo = AuditLogRepository(session)

            # Verify the employee exists and is a Supervisor.
            employee = session.get(Employee, actor_id)

            if (
                employee is None
                or employee.role != "Supervisor"
            ):
                raise ValueError("FORBIDDEN_ROLE")

            request = requests_repo.get_by_id(
                review_request_id
            )

            if request is None or request.thread_id is None:
                raise ValueError("NOT_FOUND")

            if request.status != "PENDING":
                raise ValueError("ALREADY_DECIDED")

            previous_decisions = decisions_repo.get_for_request(
                review_request_id
            )

            # Prevent the same Supervisor deciding twice.
            if any(
                item.performed_by == actor_id
                for item in previous_decisions
            ):
                raise ValueError("SECOND_SUPERVISOR")

            decision_value = {
                "approve": "APPROVED",
                "reject": "REJECTED",
            }[decision]

            decision_id = (
                f"DEC-{uuid4().hex[:12].upper()}"
            )

            # Record the audit event.
            audit_id = audit_repo.add(
                entity_name="review_decision",
                entity_id=decision_id,
                action_type=f"APPROVAL_{decision_value}",
                performed_by=actor_id,
                details=json.dumps({
                    "review_request_id": review_request_id,
                    "reason": reason,
                }),
            )

            # Record the Supervisor decision.
            review_decision = ReviewDecision(
                decision_id=decision_id,
                review_request_id=review_request_id,
                decision=decision_value,
                decision_reason=reason,
                decision_date=datetime.now(timezone.utc),
                performed_by=actor_id,
                audit_id=audit_id,
            )

            decisions_repo.add(review_decision)

            approvals = {
                item.performed_by
                for item in previous_decisions
                if item.decision == "APPROVED"
                and item.performed_by is not None
            }

            if decision_value == "APPROVED":
                approvals.add(actor_id)

            current_approvals = len(approvals)

            required_approvals = request.required_approvals

            if required_approvals not in (1, 2):
                raise ValueError("INVALID_APPROVAL_CONFIGURATION")

            if decision_value == "REJECTED":
                request.status = "REJECTED"

            elif current_approvals >= required_approvals:
                request.status = "APPROVED"

            else:
                request.status = "PENDING"

            session.flush()

            return {
                "review_request_id": review_request_id,
                "decision_id": decision_id,
                "decision": decision_value,
                "status": request.status,
                "current_approvals": current_approvals,
                "required_approvals": required_approvals,
                "audit_event_id": f"AUD-{audit_id:06d}",
                "thread_id": request.thread_id,
                "ready_to_resume": request.status in {
                    "APPROVED",
                    "REJECTED",
                },
                "proposed_action": request.proposed_action,
            }

    def claim_execution(self, review_request_id: str):

        with self.db.transaction() as session:

            statement = (
                update(ReviewRequest)
                .where(
                    ReviewRequest.review_request_id
                    == review_request_id,
                    ReviewRequest.status.in_(
                        ["APPROVED", "REJECTED"]
                    ),
                    ReviewRequest.execution_status
                    == "NOT_STARTED",
                    ReviewRequest.thread_id.is_not(None),
                )
                .values(
                    execution_status="EXECUTING"
                )
            )

            result = session.execute(statement)

            if result.rowcount != 1:
                raise ValueError(
                    "EXECUTION_ALREADY_CLAIMED"
                )

            request = session.get(
                ReviewRequest,
                review_request_id,
            )

            return {
                "review_request_id": request.review_request_id,
                "thread_id": request.thread_id,
                "decision": request.status,
                "complaint_id": request.complaint_id,
            }
    
    def set_execution_status(
        self,
        review_request_id: str,
        status: str,
    ):

        if status not in {
            "COMPLETED",
            "FAILED",
            "UNKNOWN",
        }:
            raise ValueError(
                "INVALID_EXECUTION_STATUS"
            )

        with self.db.transaction() as session:

            request = session.get(
                ReviewRequest,
                review_request_id,
            )

            if request is None:
                raise ValueError("NOT_FOUND")

            if request.execution_status != "EXECUTING":
                raise ValueError(
                    "INVALID_EXECUTION_STATE"
                )

            request.execution_status = status

            session.flush()
    
    def get_execution_authorization(
        self,
        review_request_id: str,
        require_claimed: bool = False,
    ):
        with self.db.transaction() as session:

            requests_repo = ReviewRequestRepository(session)
            decisions_repo = ReviewDecisionRepository(session)

            request = requests_repo.get_by_id(
                review_request_id
            )

            if request is None:
                raise ValueError("NOT_FOUND")

            if request.status not in {
                "APPROVED",
                "REJECTED",
            }:
                raise ValueError("APPROVAL_NOT_COMPLETE")

            if require_claimed:
                if request.execution_status != "EXECUTING":
                    raise ValueError("EXECUTION_NOT_CLAIMED")
            else:
                if request.execution_status != "NOT_STARTED":
                    raise ValueError("EXECUTION_ALREADY_CLAIMED")

            if not request.thread_id:
                raise ValueError("MISSING_THREAD_ID")

            decisions = decisions_repo.get_for_request(
                review_request_id
            )

            approvals = {
                item.performed_by
                for item in decisions
                if item.decision == "APPROVED"
                and item.performed_by is not None
            }

            if request.status == "APPROVED":

                if request.required_approvals not in (1, 2):
                    raise ValueError(
                        "INVALID_APPROVAL_CONFIGURATION"
                    )

                if len(approvals) < request.required_approvals:
                    raise ValueError(
                        "INSUFFICIENT_APPROVALS"
                    )

            elif not any(
                item.decision == "REJECTED"
                and item.performed_by is not None
                for item in decisions
            ):
                raise ValueError(
                    "MISSING_REJECTION_DECISION"
                )

            return {
                "review_request_id": request.review_request_id,
                "complaint_id": request.complaint_id,
                "thread_id": request.thread_id,
                "decision": request.status,
                "proposed_action": request.proposed_action,
                "evidence": json.loads(request.evidence or "{}"),
            }

    def create_recommendation_review(
        self,
        thread_id: str,
        recommendation: dict,
        automated_review: dict,
        actor_id: str,
        actor_role: str,
    ):
        if actor_role not in {"Analyst", "Supervisor"}:
            raise ValueError("FORBIDDEN_ROLE")

        if automated_review.get("decision") != "pass":
            raise ValueError("AUTOMATED_REVIEW_NOT_PASSED")

        if not recommendation.get("human_review_required"):
            raise ValueError("HUMAN_REVIEW_NOT_REQUIRED")

        complaint_id = recommendation.get("complaint_id")

        if not complaint_id:
            raise ValueError("MISSING_COMPLAINT_ID")

        with self.db.transaction() as session:
            requests_repo = ReviewRequestRepository(session)

            existing = requests_repo.get_pending_for_complaint(
                complaint_id
            )

            if existing is not None:
                raise ValueError("PENDING_APPROVAL_EXISTS")

            review_request_id = (
                f"APR-{uuid4().hex[:12].upper()}"
            )

            review_request = ReviewRequest(
                review_request_id=review_request_id,
                complaint_id=complaint_id,
                recommendation_id=None,
                reviewer_id=None,
                requested_at=datetime.now(timezone.utc),
                status="PENDING",
                execution_status="NOT_STARTED",
                thread_id=str(thread_id),
                proposed_action="recommendation_review",
                amount_cad=None,
                approval_level="SUPERVISOR",
                required_approvals=1,
                evidence=json.dumps({
                    "recommendation": recommendation,
                    "automated_review": automated_review,
                    "requested_by": actor_id,
                    "requested_role": actor_role,
                }),
            )

            requests_repo.add(review_request)

            return {
                "review_request_id": review_request_id,
                "complaint_id": complaint_id,
                "status": "PENDING",
                "approval_level": "SUPERVISOR",
                "required_approvals": 1,
            }