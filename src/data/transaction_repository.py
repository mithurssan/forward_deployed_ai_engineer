from sqlalchemy import select
from sqlalchemy.orm import Session

from src.app.models.transaction import Transaction


class TransactionRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_for_account(self, account_id: str):
        statement = (
            select(Transaction)
            .where(Transaction.account_id == account_id)
            .order_by(
                Transaction.processed_at,
                Transaction.transaction_id,
            )
        )

        return list(
            self.session.scalars(statement).all()
        )