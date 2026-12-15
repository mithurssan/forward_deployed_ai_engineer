from datetime import datetime
from sqlalchemy import (DateTime, ForeignKey, Integer, Text, text,)
from sqlalchemy.orm import Mapped, mapped_column
from src.app.models.base import Base
from src.app.models.employee import Employee

class AuditLog(Base):
    __tablename__ = "audit_log"

    audit_id: Mapped[int] = mapped_column(Integer,primary_key=True,autoincrement=True,)
    entity_name: Mapped[str] = mapped_column(Text,nullable=False,)
    entity_id: Mapped[str] = mapped_column(Text,nullable=False,)
    action_type: Mapped[str] = mapped_column(Text,nullable=False,)
    performed_by: Mapped[str | None] = mapped_column(Text,ForeignKey("employee.employee_id"),nullable=True,)
    event_timestamp: Mapped[datetime | None] = mapped_column(DateTime,server_default=text("CURRENT_TIMESTAMP"),nullable=True,)
    details: Mapped[str | None] = mapped_column(Text,nullable=True,)
