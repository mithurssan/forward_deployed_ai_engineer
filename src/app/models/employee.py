from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from src.app.models.base import Base


class Employee(Base):
    __tablename__ = "employee"

    employee_id: Mapped[str] = mapped_column(String,primary_key=True,)
    first_name: Mapped[str] = mapped_column(String)
    last_name: Mapped[str] = mapped_column(String)
    email: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String)