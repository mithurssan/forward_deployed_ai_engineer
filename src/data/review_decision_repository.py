from sqlalchemy import select
from sqlalchemy.orm import Session

from src.app.models.review_decision import ReviewDecision


class ReviewDecisionRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_for_request(self, review_request_id: str):
        statement = (
            select(ReviewDecision)
            .where(
                ReviewDecision.review_request_id
                == review_request_id
            )
            .order_by(
                ReviewDecision.decision_date,
                ReviewDecision.decision_id,
            )
        )

        return list(
            self.session.scalars(statement).all()
        )

    def add(self, decision: ReviewDecision):
        self.session.add(decision)
        self.session.flush()

        return decision.decision_id