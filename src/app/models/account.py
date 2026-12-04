from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from src.app.models.base import Base


class Account(Base):
    __tablename__ = "account"

    account_id: Mapped[str] = mapped_column(String,primary_key=True,)
    customer_id: Mapped[str] = mapped_column(String,ForeignKey("customer.customer_id"),)
    account_number: Mapped[str] = mapped_column(String,)
    account_type: Mapped[str] = mapped_column(String,)
    status: Mapped[str] = mapped_column(String,)
    current_balance: Mapped[Decimal] = mapped_column(Numeric,)
    opened_date: Mapped[date] = mapped_column(Date,)