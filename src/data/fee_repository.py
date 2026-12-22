from sqlalchemy import select
from sqlalchemy.orm import Session

from src.app.models.fee import Fee


class FeeRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_for_account(self, account_id: str):
        statement = (
            select(Fee)
            .where(Fee.account_id == account_id)
            .order_by(
                Fee.charged_at,
                Fee.fee_id,
            )
        )

        return list(
            self.session.scalars(statement).all()
        )