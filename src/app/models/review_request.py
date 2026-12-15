from datetime import datetime
from decimal import Decimal

from sqlalchemy import (DateTime, ForeignKey, Integer, Numeric, String, Text,)

from sqlalchemy.orm import Mapped, mapped_column

from src.app.models.base import Base


class ReviewRequest(Base):

    __tablename__ = "review_request"

    review_request_id: Mapped[str] = mapped_column(String,primary_key=True,)
    complaint_id: Mapped[str] = mapped_column(String,ForeignKey("complaint.complaint_id"),nullable=False,)
    recommendation_id: Mapped[str | None] = mapped_column(String,nullable=True,)
    reviewer_id: Mapped[str | None] = mapped_column(String,ForeignKey("employee.employee_id"),nullable=True,)
    requested_at: Mapped[datetime | None] = mapped_column(DateTime,nullable=True,)
    status: Mapped[str | None] = mapped_column(String,nullable=True,)
    thread_id: Mapped[str | None] = mapped_column(String,nullable=True,)
    proposed_action: Mapped[str | None] = mapped_column(Text,nullable=True,)
    amount_cad: Mapped[Decimal | None] = mapped_column(Numeric(12, 2),nullable=True,)
    approval_level: Mapped[str | None] = mapped_column(String,nullable=True,)
    required_approvals: Mapped[int | None] = mapped_column(Integer,nullable=True,)
    evidence: Mapped[str | None] = mapped_column(Text,nullable=True,)
    execution_status: Mapped[str | None] = mapped_column(String,nullable=True,)