from datetime import datetime

from sqlalchemy import (DateTime, ForeignKey, Integer, String, Text,)
from sqlalchemy.orm import Mapped, mapped_column

from src.app.models.base import Base


class ReviewDecision(Base):

    __tablename__ = "review_decision"

    decision_id: Mapped[str] = mapped_column(String, primary_key=True,)
    review_request_id: Mapped[str] = mapped_column(String,ForeignKey("review_request.review_request_id"),nullable=False,)
    decision: Mapped[str | None] = mapped_column(String,nullable=True,)
    decision_reason: Mapped[str | None] = mapped_column(Text,nullable=True,)
    decision_date: Mapped[datetime | None] = mapped_column(DateTime,nullable=True,)
    performed_by: Mapped[str | None] = mapped_column(String,ForeignKey("employee.employee_id"),nullable=True,)
    audit_id: Mapped[int | None] = mapped_column(Integer,ForeignKey("audit_log.audit_id"),nullable=True,)
