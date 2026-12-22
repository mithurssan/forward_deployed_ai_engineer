from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
)

from sqlalchemy.orm import Mapped, mapped_column

from src.app.models.base import Base


class Fee(Base):
    __tablename__ = "fee"

    fee_id: Mapped[str] = mapped_column(
        String,
        primary_key=True,
    )

    account_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("account.account_id"),
        nullable=False,
    )

    transaction_id: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )

    fee_type: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    charged_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    reversed_flag: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        default=0,
    )