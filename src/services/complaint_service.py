"""Complaint service: business rules for complaints."""
import json
from uuid import uuid4
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal

from src.app.models.case_note import CaseNote
from src.app.models.audit_log import AuditLog

from src.data.case_note_repository import CaseNoteRepository
from src.data.audit_log_repository import AuditLogRepository

from src.app.models.complaint import Complaint
from src.data.account_repository import AccountRepository
from src.data.complaint_repository import ComplaintRepository
from src.data.customer_repository import CustomerRepository
from src.data.history_repository import HistoryRepository
from src.data.service_request_repository import ServiceRequestRepository
from src.data.fee_repository import FeeRepository
from src.data.transaction_repository import TransactionRepository
from src.domain.errors import (
    AccountNotFound,
    ApprovalRequired,
    ComplaintNotFound,
    CustomerNotFound,
    ForbiddenRole,
    InvalidTransition,
)

from src.domain.models import (
    CLOSABLE,
    ComplaintStatus,
    Role,
    needs_approval,
    transition_problem,
)


@dataclass
class Repositories:
    customers: object
    accounts: object
    complaints: object
    history: object
    requests: object
    notes: object
    audit: object
    fees: object
    transactions: object


def make_repositories(session):
    return Repositories(
        CustomerRepository(session),
        AccountRepository(session),
        ComplaintRepository(session),
        HistoryRepository(session),
        ServiceRequestRepository(session),
        CaseNoteRepository(session),
        AuditLogRepository(session),
        FeeRepository(session),
        TransactionRepository(session),
    )


def audit_event_id_for(history_id: int) -> str:
    return f"AUD-{history_id:06d}"


def _v(value):
    """Enum member or plain string -> plain string."""
    return getattr(value, "value", value)


class ComplaintService:

    def __init__(self, db, repository_factory=make_repositories, today=date.today):
        self.db = db
        self.repository_factory = repository_factory
        self.today = today

    def list_complaints(
        self,
        limit: int = 50,
        offset: int = 0,
    ):
        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            result = repos.complaints.list_complaints(
                limit=limit,
                offset=offset,
            )

            complaints = result["complaints"]

            return {
                "items": [
                    {
                        "complaint_id": complaint.complaint_id,
                        "customer_id": complaint.customer_id,
                        "account_id": complaint.account_id,
                        "category": _v(complaint.category),
                        "status": _v(complaint.status),
                        "priority": _v(complaint.priority),
                        "received_at": complaint.received_at,
                        "assigned_analyst_id": (
                            complaint.assigned_analyst_id
                        ),
                    }
                    for complaint in complaints
                ],
                "total": result["total"],
                "limit": limit,
                "offset": offset,
            }


    def get_customer(self, customer_id: str):
        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            customer = repos.customers.get_by_id(customer_id)

            if customer is None:
                raise CustomerNotFound(
                    f"Customer {customer_id} not found."
                )

            return {
                "customer_id": customer.customer_id,
                "first_name": customer.first_name,
                "last_name": customer.last_name,
                "email": customer.email,
                "phone_number": customer.phone_number,
                "segment": customer.segment,
                "date_created": customer.date_created,
            }

    def get_accounts(self, customer_id: str):
        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            customer = repos.customers.get_by_id(customer_id)

            if customer is None:
                raise CustomerNotFound(
                    f"Customer {customer_id} not found."
                )

            accounts = repos.accounts.get_for_customer(customer_id)

            return {
                "customer_id": customer_id,
                "accounts": [
                    {
                        "account_id": account.account_id,
                        "customer_id": account.customer_id,
                        "account_number": account.account_number,
                        "account_type": account.account_type,
                        "status": account.status,
                        "current_balance": account.current_balance,
                        "opened_date": account.opened_date,
                    }
                    for account in accounts
                ],
            }

    def get_account_fees(self, account_id: str):
        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            account = repos.accounts.get_by_id(account_id)

            if account is None:
                raise AccountNotFound(
                    f"Account {account_id} not found."
                )

            fees = repos.fees.get_for_account(account_id)

            return {
                "account_id": account_id,
                "fees": [
                    {
                        "fee_id": fee.fee_id,
                        "account_id": fee.account_id,
                        "transaction_id": fee.transaction_id,
                        "fee_type": fee.fee_type,
                        "amount": str(fee.amount),
                        "charged_at": fee.charged_at,
                        "reversed_flag": fee.reversed_flag,
                    }
                    for fee in fees
                ],
            }
            
    def get_account_transactions(self, account_id: str):
        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            account = repos.accounts.get_by_id(account_id)

            if account is None:
                raise AccountNotFound(
                    f"Account {account_id} not found."
                )

            transactions = repos.transactions.get_for_account(
                account_id
            )

            return {
                "account_id": account_id,
                "transactions": [
                    {
                        "transaction_id": transaction.transaction_id,
                        "account_id": transaction.account_id,
                        "transaction_type": transaction.transaction_type,
                        "amount": str(transaction.amount),
                        "processed_at": transaction.processed_at,
                        "balance_before": (
                            str(transaction.balance_before)
                            if transaction.balance_before is not None
                            else None
                        ),
                        "balance_after": (
                            str(transaction.balance_after)
                            if transaction.balance_after is not None
                            else None
                        ),
                        "description": transaction.description,
                    }
                    for transaction in transactions
                ],
            }

    def get_complaint(self, complaint_id: str):
        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            complaint = repos.complaints.get_by_id(complaint_id)

            if complaint is None:
                raise ComplaintNotFound(
                    f"Complaint {complaint_id} not found."
                )

            return self._complaint_with_children(
                complaint,
                repos,
            )

    def _complaint_with_children(self, complaint, repos):
        history = repos.history.get_for_complaint(
            complaint.complaint_id
        )

        requests = repos.requests.get_for_customer_and_account(
            complaint.customer_id,
            complaint.account_id,
        )

        notes = repos.notes.get_for_complaint(
            complaint.complaint_id
        )
        

        history_data = [
            {
                "history_id": item.history_id,
                "old_status": _v(item.old_status),
                "new_status": _v(item.new_status),
                "changed_by": _v(item.changed_by),
                "changed_at": item.changed_at,
                "comments": item.comments,
            }
            for item in history
        ]

        request_data = [
            {
                "request_id": item.request_id,
                "customer_id": item.customer_id,
                "account_id": item.account_id,
                "request_type": item.request_type,
                "status": item.status,
                "created_at": item.created_at,
                "closed_at": item.closed_at,
            }
            for item in requests
        ]

        notes_data = [
            {
                "note_id": note.note_id,
                "note_text": note.note_text,
                "evidence_references": json.loads(
                    note.evidence_references
                ),
                "created_by": note.created_by,
                "created_at": note.created_at,
                "audit_event_id": note.audit_event_id,
            }
            for note in notes
        ]

        return {
            "complaint_id": complaint.complaint_id,
            "customer_id": complaint.customer_id,
            "account_id": complaint.account_id,
            "channel": _v(complaint.channel),
            "category": _v(complaint.category),
            "complaint_text": complaint.complaint_text,
            "priority": _v(complaint.priority),
            "status": _v(complaint.status),
            "received_at": complaint.received_at,
            "assigned_analyst_id": complaint.assigned_analyst_id,
            "history": history_data,
            "related_service_requests": request_data,
            "notes": notes_data,
        }

    def get_customer_complaint_history(self, customer_id: str):
        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            customer = repos.customers.get_by_id(customer_id)

            if customer is None:
                raise CustomerNotFound(
                    f"Customer {customer_id} not found."
                )

            complaints = repos.complaints.get_for_customer(
                customer_id
            )

            return [
                {
                    "complaint_id": complaint.complaint_id,
                    "customer_id": complaint.customer_id,
                    "account_id": complaint.account_id,
                    "channel": _v(complaint.channel),
                    "category": _v(complaint.category),
                    "complaint_text": complaint.complaint_text,
                    "priority": _v(complaint.priority),
                    "status": _v(complaint.status),
                    "received_at": complaint.received_at,
                    "assigned_analyst_id": complaint.assigned_analyst_id,
                }
                for complaint in complaints
            ]

    def create_complaint(
        self,
        customer_id: str,
        account_id: str,
        category: str,
        channel: str,
        priority: str,
        complaint_text: str | None = None,
    ):
        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            customer = repos.customers.get_by_id(customer_id)

            if customer is None:
                raise CustomerNotFound(
                    f"Customer {customer_id} not found."
                )

            account = repos.accounts.get_by_id(account_id)

            if account is None:
                raise AccountNotFound(
                    f"Account {account_id} not found."
                )

            if account.customer_id != customer_id:
                raise AccountNotFound(
                    f"Account {account_id} does not belong "
                    f"to customer {customer_id}."
                )

            complaint_id = repos.complaints.next_id()
            received_at = datetime.now(timezone.utc)

            complaint = Complaint(
                complaint_id=complaint_id,
                customer_id=customer_id,
                account_id=account_id,
                channel=channel,
                category=category,
                complaint_text=complaint_text,
                priority=priority,
                status=ComplaintStatus.OPEN.value,
                received_at=received_at,
                assigned_analyst_id=None,
            )

            repos.complaints.create(complaint)

            repos.history.add(
                complaint_id=complaint_id,
                old_status=None,
                new_status=ComplaintStatus.OPEN.value,
                changed_at=received_at,
                changed_by="System",
                comments="Complaint created.",
            )

            return complaint_id

    def validate_status_change(
    self,
    complaint_id: str,
    target_status: str,
    role: str,
) -> dict:
        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            complaint = repos.complaints.get_by_id(
                complaint_id
            )

            if complaint is None:
                raise ComplaintNotFound(
                    f"Complaint {complaint_id} not found."
                )

            current_status = _v(complaint.status)
            target_status = _v(target_status)
            role = _v(role)

            problem = transition_problem(
                current_status,
                target_status,
                role,
            )

            if problem == "INVALID_TRANSITION":
                raise InvalidTransition(
                    f"Cannot change complaint from "
                    f"{current_status} to {target_status}."
                )

            if problem == "FORBIDDEN_ROLE":
                raise ForbiddenRole(
                    f"{role} cannot perform this status transition."
                )

            return {
                "complaint_id": complaint_id,
                "current_status": current_status,
                "target_status": target_status,
                "role": role,
                "valid": True,
            }


    def change_status(
        self,
        complaint_id: str,
        target_status: str,
        reason: str,
        role,
        actor_id: str | None = None,
    ):
        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            complaint = repos.complaints.get_by_id(
                complaint_id
            )

            if complaint is None:
                raise ComplaintNotFound(
                    f"Complaint {complaint_id} not found."
                )

            current_status = _v(complaint.status)
            target_status = _v(target_status)
            role = _v(role)

            problem = transition_problem(
                current_status,
                target_status,
                role,
            )

            if problem == "INVALID_TRANSITION":
                message = (
                    f"Cannot change complaint from "
                    f"{current_status} to {target_status}"
                )

                if target_status == ComplaintStatus.CLOSED.value:
                    message += "; use close_complaint."

                raise InvalidTransition(message)

            if problem == "FORBIDDEN_ROLE":
                raise ForbiddenRole(
                    f"{role} cannot perform this status transition."
                )

            changed_at = datetime.now(timezone.utc)

            repos.complaints.update_status(
                complaint_id,
                target_status,
            )

            history_id = repos.history.add(
                complaint_id=complaint_id,
                old_status=current_status,
                new_status=target_status,
                changed_at=changed_at,
                changed_by=actor_id,
                comments=reason,
            )

            return {
                "complaint_id": complaint_id,
                "previous_status": current_status,
                "status": target_status,
                "reason": reason,
                "changed_by": actor_id,
                "changed_by_role": role,
                "changed_at": changed_at,
                "audit_event_id": audit_event_id_for(history_id),
            }

    def close(
        self,
        complaint_id: str,
        compensation_cad=Decimal("0"),
        role="Supervisor",
        actor_id: str | None = None,
    ):
        role = _v(role)

        if role != Role.SUPERVISOR.value:
            raise ForbiddenRole(
                "Only a Supervisor may close a complaint."
            )

        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            complaint = repos.complaints.get_by_id(
                complaint_id
            )

            if complaint is None:
                raise ComplaintNotFound(
                    f"Complaint {complaint_id} not found."
                )

            current_status = _v(complaint.status)

            if ComplaintStatus(current_status) not in CLOSABLE:
                raise InvalidTransition(
                    f"Complaint in status {current_status} "
                    "cannot be closed."
                )

            if needs_approval(compensation_cad):
                raise ApprovalRequired(
                    "Compensation requires approval."
                )

            closed_status = ComplaintStatus.CLOSED.value
            changed_at = datetime.now(timezone.utc)

            repos.complaints.update_status(
                complaint_id,
                closed_status,
            )

            history_id = repos.history.add(
                complaint_id=complaint_id,
                old_status=current_status,
                new_status=closed_status,
                changed_at=changed_at,
                changed_by=actor_id,
                comments="Complaint closed.",
            )

            return {
                "complaint_id": complaint_id,
                "previous_status": current_status,
                "status": closed_status,
                "closed_at": changed_at,
                "closed_by": actor_id,
                "approval_id": None,
                "audit_event_id": audit_event_id_for(history_id),
            }

    def create_case_note(
        self,
        complaint_id: str,
        note_text: str,
        evidence_references: list[str],
        actor_id: str,
    ):
        with self.db.transaction() as session:
            repos = self.repository_factory(session)

            complaint = repos.complaints.get_by_id(complaint_id)

            if complaint is None:
                raise ComplaintNotFound(
                    f"Complaint {complaint_id} not found."
                )

            if complaint.status == ComplaintStatus.CLOSED.value:
                raise InvalidTransition(
                    "Cannot add notes to a closed complaint."
                )

            note_id = f"NOTE-{uuid4().hex[:12].upper()}"
            created_at = datetime.now(timezone.utc)

            audit_id = repos.audit.add(
                entity_name="case_note",
                entity_id=note_id,
                action_type="CASE_NOTE_CREATED",
                performed_by=actor_id,
                details=json.dumps({
                    "complaint_id": complaint_id,
                    "evidence_references": evidence_references,
                }),
            )

            audit_event_id = f"AUD-{audit_id:06d}"

            note = CaseNote(
                note_id=note_id,
                complaint_id=complaint_id,
                note_text=note_text.strip(),
                evidence_references=json.dumps(
                    evidence_references
                ),
                created_by=actor_id,
                created_at=created_at,
                audit_event_id=audit_event_id,
            )

            repos.notes.add(note)

            return {
                "note_id": note_id,
                "complaint_id": complaint_id,
                "audit_event_id": audit_event_id,
            }
