from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.app.models.complaint_status_history import ComplaintStatusHistory


class HistoryRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_for_complaint(self, complaint_id: str):
        statement = (
            select(ComplaintStatusHistory)
            .where(ComplaintStatusHistory.complaint_id == complaint_id)
            .order_by(
                ComplaintStatusHistory.changed_at,
                ComplaintStatusHistory.history_id,
            )
        )

        return list(self.session.scalars(statement).all())

    def add(
        self,
        complaint_id: str,
        old_status: str | None,
        new_status: str,
        changed_at: datetime,
        changed_by: str,
        comments: str | None = None,
    ):
        history = ComplaintStatusHistory(
            complaint_id=complaint_id,
            old_status=old_status,
            new_status=new_status,
            changed_by=changed_by,
            changed_at=changed_at,
            comments=comments,
        )

        self.session.add(history)
        self.session.flush()

        return history.history_id