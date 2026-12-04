from sqlalchemy import select
from sqlalchemy.orm import Session

from src.app.models.service_request import ServiceRequest


class ServiceRequestRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_for_customer_and_account(self, customer_id: str, account_id: str):
        statement = (
            select(ServiceRequest)
            .where(
                ServiceRequest.customer_id == customer_id,
                ServiceRequest.account_id == account_id,
            )
            .order_by(ServiceRequest.created_at, ServiceRequest.request_id)
        )

        return list(self.session.scalars(statement).all())