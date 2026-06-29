from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.middleware.tenant import get_tenant_id
from app.core.auth import RoleChecker, get_current_user
from app.repositories.job import JobRepository
from app.schemas.domain import JobCreate, JobUpdate, JobResponse
from app.models.domain import Job, User
from uuid import UUID
from typing import List

router = APIRouter()

# Enforce manager or admin roles for creating dispatches
require_management = RoleChecker(["Owner", "Admin", "Manager"])

@router.get("/", response_model=List[JobResponse])
def read_jobs(
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    repo = JobRepository(db, tenant_id=tenant_id)
    return repo.get_all()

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
    for field, value in update_data.items():
        setattr(job, field, value)
        
    db.commit()
    db.refresh(job)
    return job
