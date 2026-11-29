from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.middleware.tenant import get_tenant_id
from app.core.auth import RoleChecker, get_current_user
from app.repositories.job import JobRepository
from app.schemas.domain import JobCreate, JobUpdate, JobResponse
from app.models.domain import Job, User, Client, Quote, AuditLog
from uuid import UUID
import uuid
import datetime
from typing import List, Optional
from pydantic import BaseModel

router = APIRouter()


def require_tenant_client(db: Session, tenant_id: UUID, client_id: UUID) -> Client:
    """A job may only reference a customer of the same workspace."""
    client = db.query(Client).filter(Client.id == client_id, Client.tenant_id == tenant_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Customer not found")
    return client

# Enforce manager or admin roles for creating dispatches
require_management = RoleChecker(["Owner", "Admin", "Manager"])

class AIJobLaunchPayload(BaseModel):
    species: str
    location: str
    base_cost: float
    hazard_premium: float
    total_estimated: float
    risk_score: float
    safety_recommendations: List[str] = []
    client_id: Optional[UUID] = None
    
    # Snapshots
    base_currency: Optional[str] = "USD"
    display_currency: Optional[str] = "USD"
    exchange_rate_used: Optional[float] = 1.0
    exchange_rate_timestamp: Optional[float] = 0.0
    currency_snapshot: Optional[dict] = None
    pricing_version: Optional[str] = "V3"
    prompt_version: Optional[str] = "V2_FewShot"
    ai_confidence: Optional[float] = 0.95
    requires_human_review: Optional[bool] = False
    is_approved: Optional[bool] = True
    gemini_output: Optional[str] = ""
    pricing_inputs: Optional[dict] = None
    region_profile: Optional[dict] = None
    risk_breakdown: Optional[dict] = None
    feature_extraction: Optional[dict] = None
    labor_breakdown: Optional[dict] = None
    equipment_breakdown: Optional[dict] = None
    travel_breakdown: Optional[dict] = None
    insurance_breakdown: Optional[dict] = None
    final_quote: Optional[dict] = None

@router.post("/launch-ai-job", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def launch_ai_job(
    payload: AIJobLaunchPayload,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    if payload.client_id:
        require_tenant_client(db, tenant_id, payload.client_id)

    try:
        client_id = payload.client_id
        if not client_id:
            existing_client = db.query(Client).filter(Client.tenant_id == tenant_id).first()
            if existing_client:
                client_id = existing_client.id
            else:
                new_client = Client(
                    id=uuid.uuid4(),
                    tenant_id=tenant_id,
                    name="AI Risk Assessment Lead",
                    email="lead@arborai.app",
                    address=payload.location
                )
                db.add(new_client)
                db.flush()
                client_id = new_client.id

        new_job = Job(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            client_id=client_id,
            title=f"AI Job: {payload.species} Hazard Mitigation",
            status="scheduled",
            location=payload.location,
            checklists={"safety_recommendations": payload.safety_recommendations, "risk_score": payload.risk_score},
            scheduled_at=datetime.datetime.utcnow() + datetime.timedelta(days=1)
        )
        db.add(new_job)
        db.flush()

        new_quote = Quote(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            job_id=new_job.id,
            base_cost=payload.base_cost,
            hazard_premium=payload.hazard_premium,
            total_estimated=payload.total_estimated,
            status="approved" if payload.is_approved else "draft",
            
            # Snapshots
            base_currency=payload.base_currency,
            display_currency=payload.display_currency,
            exchange_rate_used=payload.exchange_rate_used,
            exchange_rate_timestamp=datetime.datetime.fromtimestamp(payload.exchange_rate_timestamp, datetime.timezone.utc) if payload.exchange_rate_timestamp else None,
            currency_snapshot=payload.currency_snapshot,
            pricing_version=payload.pricing_version,
            prompt_version=payload.prompt_version,
            ai_confidence=payload.ai_confidence,
            requires_human_review=payload.requires_human_review or False,
            is_approved=payload.is_approved if payload.is_approved is not None else True,
            gemini_output=payload.gemini_output,
            pricing_inputs=payload.pricing_inputs,
            region_profile=payload.region_profile,
            risk_breakdown=payload.risk_breakdown,
            feature_extraction=payload.feature_extraction,
            labor_breakdown=payload.labor_breakdown,
            equipment_breakdown=payload.equipment_breakdown,
            travel_breakdown=payload.travel_breakdown,
            insurance_breakdown=payload.insurance_breakdown,
            final_quote=payload.final_quote
        )
        db.add(new_quote)

        audit = AuditLog(
            tenant_id=tenant_id,
            user_id=current_user.id,
            action="launch_ai_job",
            target_table="jobs",
            details={
                "job_id": str(new_job.id),
                "quote_id": str(new_quote.id),
                "risk_score": payload.risk_score
            }
        )
        db.add(audit)

        db.commit()
        db.refresh(new_job)
        return new_job
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to launch AI job: {str(e)}"
        )


@router.get("/", response_model=List[JobResponse])
def read_jobs(
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user),
    limit: int = 100,
    offset: int = 0
):
    repo = JobRepository(db, tenant_id=tenant_id)
    return repo.get_all(limit=limit, offset=offset)

@router.get("/{job_id}", response_model=JobResponse)
def read_job(
    job_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    repo = JobRepository(db, tenant_id=tenant_id)
    job = repo.get_by_id(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.post("/", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    job_in: JobCreate,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(require_management)
):
    require_tenant_client(db, tenant_id, job_in.client_id)
    repo = JobRepository(db, tenant_id=tenant_id)
    job = Job(
        tenant_id=tenant_id,
        client_id=job_in.client_id,
        title=job_in.title,
        status=job_in.status,
        location=job_in.location,
        checklists=job_in.checklists,
        scheduled_at=job_in.scheduled_at
    )
    return repo.create(job)

@router.put("/{job_id}", response_model=JobResponse)
def update_job(
    job_id: UUID,
    job_in: JobUpdate,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    repo = JobRepository(db, tenant_id=tenant_id)
    job = repo.get_by_id(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    update_data = job_in.model_dump(exclude_unset=True)
    if current_user.role == "Technician":
        forbidden_fields = {"location", "scheduled_at"}
        if any(f in update_data for f in forbidden_fields):
            raise HTTPException(
                status_code=403,
                detail="Technicians are only permitted to update status and checklists."
            )
            
    for field, value in update_data.items():
        setattr(job, field, value)
        
    db.commit()
    db.refresh(job)
    return job
