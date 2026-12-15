from sqlalchemy import select
from sqlalchemy.orm import Session

from src.app.models.case_note import CaseNote


class CaseNoteRepository:

    def __init__(self, session: Session):
        self.session = session

    def add(self, note: CaseNote) -> str:

        self.session.add(note)
        self.session.flush()

        return note.note_id

    def get_for_complaint(self, complaint_id: str):

        statement = (
            select(CaseNote)
            .where(
                CaseNote.complaint_id == complaint_id
            )
            .order_by(
                CaseNote.created_at,
                CaseNote.note_id,
            )
        )

        return list(
            self.session.scalars(statement).all()
        )