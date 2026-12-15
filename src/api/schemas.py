from pydantic import BaseModel, Field

class ComplaintCreate(BaseModel):
    customer_id: str
    account_id: str
    category: str
    channel: str
    priority: str
    complaint_text: str | None = None

class ComplaintCreated(BaseModel):
    complaint_id: str

class ComplaintStatusUpdate(BaseModel):
    status: str
    reason: str
    role: str
    actor_id: str | None = None

class ErrorResponse(BaseModel):
    code: str
    message: str
    correlation_id: str

class CaseNoteCreate(BaseModel):
    note_text: str = Field(min_length=10)
    evidence_references: list[str] = Field(
        default_factory=list
    )

class CaseNoteCreated(BaseModel):
    note_id: str
    complaint_id: str
    audit_event_id: str