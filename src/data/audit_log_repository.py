from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.app.models.audit_log import AuditLog


class AuditLogRepository:

    def __init__(self, session: Session):
        self.session = session

    def add(
        self,
        entity_name: str,
        entity_id: str,
        action_type: str,
        performed_by: str,
        details: str | None = None,
    ) -> int:

        audit = AuditLog(
            entity_name=entity_name,
            entity_id=entity_id,
            action_type=action_type,
            performed_by=performed_by,
            event_timestamp=datetime.now(timezone.utc),
            details=details,
        )

        self.session.add(audit)
        self.session.flush()

        return audit.audit_id