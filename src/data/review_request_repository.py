from sqlalchemy import select
from sqlalchemy.orm import Session

from src.app.models.review_request import ReviewRequest


class ReviewRequestRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, review_request_id: str):
        return self.session.get(
            ReviewRequest,
            review_request_id,
        )

    def get_pending(self):
        statement = (
            select(ReviewRequest)
            .where(
                ReviewRequest.status == "PENDING",
                ReviewRequest.thread_id.is_not(None),
            )
            .order_by(
                ReviewRequest.requested_at,
                ReviewRequest.review_request_id,
            )
        )

        return list(
            self.session.scalars(statement).all()
        )

    def get_pending_for_complaint(
        self,
        complaint_id: str,
    ):
        statement = (
            select(ReviewRequest)
            .where(
                ReviewRequest.complaint_id == complaint_id,
                ReviewRequest.status == "PENDING",
                ReviewRequest.thread_id.is_not(None),
            )
            .order_by(ReviewRequest.requested_at)
        )

        return self.session.scalar(statement)


    def add(self, request: ReviewRequest):
        self.session.add(request)
        self.session.flush()

        return request.review_request_id