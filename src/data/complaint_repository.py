from sqlalchemy import select, func
from sqlalchemy.orm import Session

from src.app.models.complaint import Complaint


class ComplaintRepository:

    def __init__(self, session: Session):
        self.session = session

    def list_complaints(
        self,
        limit: int = 50,
        offset: int = 0,
    ):
        statement = (
            select(Complaint)
            .order_by(
                Complaint.received_at.desc(),
                Complaint.complaint_id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )

        complaints = self.session.scalars(statement).all()

        total = self.session.scalar(
            select(func.count()).select_from(Complaint)
        )

        return {
            "complaints": list(complaints),
            "total": total,
        }

    def get_by_id(self, complaint_id: str):
        return self.session.get(Complaint, complaint_id)

    def get_for_customer(self, customer_id: str):
        statement = select(Complaint).where(
            Complaint.customer_id == customer_id
        )

        return list(self.session.scalars(statement).all())

    def update_status(self, complaint_id: str, status: str):
        complaint = self.get_by_id(complaint_id)

        if complaint is None:
            return 0

        complaint.status = status

        self.session.flush()

        return 1

    def next_id(self):
        statement = (
            select(Complaint.complaint_id)
            .where(Complaint.complaint_id.like("CMP%"))
            .order_by(Complaint.complaint_id.desc())
            .limit(1)
        )

        highest_id = self.session.scalar(statement)

        if highest_id is None:
            return "CMP001"

        number = int(highest_id[3:]) + 1

        return f"CMP{number:03d}"

    def create(self, complaint: Complaint):
        self.session.add(complaint)
        self.session.flush()

        return complaint.complaint_id