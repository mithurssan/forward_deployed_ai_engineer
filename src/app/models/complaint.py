from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.app.models.base import Base


class Complaint(Base):
    __tablename__ = "complaint"

    complaint_id: Mapped[str] = mapped_column(String,primary_key=True,)
    customer_id: Mapped[str] = mapped_column(String,ForeignKey("customer.customer_id"),)
    account_id: Mapped[str] = mapped_column(String,ForeignKey("account.account_id"),)
    channel: Mapped[str] = mapped_column(String,)
    category: Mapped[str] = mapped_column(String,)
    complaint_text: Mapped[str] = mapped_column(Text,)
    priority: Mapped[str] = mapped_column(String,)
    status: Mapped[str] = mapped_column(String,)
    received_at: Mapped[datetime] = mapped_column(DateTime,)
    assigned_analyst_id: Mapped[str | None] = mapped_column(String,nullable=True,)