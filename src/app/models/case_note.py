from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.app.models.base import Base


class CaseNote(Base):
    __tablename__ = "case_note"

    note_id: Mapped[str] = mapped_column(String,primary_key=True,)
    complaint_id: Mapped[str] = mapped_column(String,ForeignKey("complaint.complaint_id"),nullable=False,)
    note_text: Mapped[str] = mapped_column(Text,nullable=False,)
    evidence_references: Mapped[str] = mapped_column(Text,nullable=False,)
    created_by: Mapped[str] = mapped_column(String,nullable=False,)
    created_at: Mapped[datetime] = mapped_column(DateTime,nullable=False,)
    audit_event_id: Mapped[str] = mapped_column(String,nullable=False,)