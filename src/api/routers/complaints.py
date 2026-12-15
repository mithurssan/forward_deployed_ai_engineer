from fastapi import APIRouter, Depends, Header, HTTPException, Query
from src.api.schemas import ComplaintCreate, ComplaintCreated, ComplaintStatusUpdate, CaseNoteCreate, CaseNoteCreated
from src.dependencies import get_complaint_service
from src.services.complaint_service import ComplaintService 
from src.domain.models import Role


router = APIRouter()

def check_role(
    x_actor_role: str = Header(...),
):
    if x_actor_role not in {
        Role.ANALYST.value,
        Role.SUPERVISOR.value,
    }:
        raise HTTPException(
            status_code=403,
            detail="FORBIDDEN_ROLE",
        )

    return x_actor_role

@router.get("/complaints")
def list_complaints(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    role: str = Depends(check_role),
    service: ComplaintService = Depends(
        get_complaint_service
    ),
):
    return service.list_complaints(
        limit=limit,
        offset=offset,
    )

@router.get("/complaints/{complaint_id}")
def get_complaint(
    complaint_id: str,
    role: str = Depends(check_role),
    service: ComplaintService = Depends(get_complaint_service),
):
    return service.get_complaint(complaint_id)


@router.post("/complaints", status_code=201, response_model=ComplaintCreated)
def create_complaint(
    complaint: ComplaintCreate,
    service: ComplaintService = Depends(get_complaint_service),
):
    complaint_id = service.create_complaint(
        customer_id=complaint.customer_id,
        account_id=complaint.account_id,
        category=complaint.category,
        channel=complaint.channel,
        priority=complaint.priority,
        complaint_text=complaint.complaint_text,
    )

    return {"complaint_id": complaint_id}


@router.patch("/complaints/{complaint_id}/status")
def update_complaint_status(
    complaint_id: str,
    request: ComplaintStatusUpdate,
    service: ComplaintService = Depends(get_complaint_service),
):
    return service.change_status(
        complaint_id=complaint_id,
        target_status=request.status,
        reason=request.reason,
        role=request.role,
        actor_id=request.actor_id,
    )

@router.post(
    "/complaints/{complaint_id}/notes",
    status_code=201,
    response_model=CaseNoteCreated,
)
def add_case_note(
    complaint_id: str,
    request: CaseNoteCreate,
    x_actor_id: str = Header(...),
    role: str = Depends(check_role),
    service: ComplaintService = Depends(get_complaint_service),
):
    return service.create_case_note(
        complaint_id=complaint_id,
        note_text=request.note_text,
        evidence_references=request.evidence_references,
        actor_id=x_actor_id,
    )