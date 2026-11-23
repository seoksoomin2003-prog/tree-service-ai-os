from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.middleware.tenant import get_tenant_id
from app.core.auth import get_current_user, RoleChecker
from app.repositories.customer import CustomerRepository
from app.schemas.domain import ClientCreate, ClientUpdate, ClientResponse
from app.models.domain import Client, User, CustomerNote, Job, Quote
from uuid import UUID
from typing import List
from pydantic import BaseModel

router = APIRouter()

require_management = RoleChecker(["Owner", "Admin", "Manager"])
require_admin = RoleChecker(["Owner", "Admin"])


class CustomerNoteCreate(BaseModel):
    note: str


@router.get("/", response_model=List[ClientResponse])
def read_customers(
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user),
    limit: int = 100,
    offset: int = 0
):
    repo = CustomerRepository(db, tenant_id=tenant_id)
    return repo.get_all(limit=limit, offset=offset)


@router.get("/{client_id}", response_model=ClientResponse)
def read_customer(
    client_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    repo = CustomerRepository(db, tenant_id=tenant_id)
    client = repo.get_by_id(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Customer not found")
    return client


@router.get("/{client_id}/details")
def read_customer_details(
    client_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    repo = CustomerRepository(db, tenant_id=tenant_id)
    client = repo.get_by_id(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Customer not found")

    jobs = db.query(Job).filter(Job.tenant_id == tenant_id, Job.client_id == client_id).limit(100).all()
    job_ids = [job.id for job in jobs]
    quotes = db.query(Quote).filter(Quote.tenant_id == tenant_id, Quote.job_id.in_(job_ids)).limit(100).all() if job_ids else []
    notes = db.query(CustomerNote).filter(CustomerNote.tenant_id == tenant_id, CustomerNote.client_id == client_id).order_by(CustomerNote.created_at.desc()).limit(100).all()

    return {
        "id": str(client.id),
        "tenant_id": str(client.tenant_id),
        "name": client.name,
        "email": client.email,
        "phone": client.phone,
        "address": client.address,
        "created_at": client.created_at,
        "jobs": [
            {
                "id": str(job.id),
                "title": job.title,
                "status": job.status,
                "location": job.location,
                "created_at": job.created_at
            }
            for job in jobs
        ],
        "quotes": [
            {
                "id": str(quote.id),
                "job_id": str(quote.job_id),
                "status": quote.status,
                "base_cost": float(quote.base_cost),
                "hazard_premium": float(quote.hazard_premium),
                "total_estimated": float(quote.total_estimated),
                "pdf_url": quote.pdf_url,
                "created_at": quote.created_at
            }
            for quote in quotes
        ],
        "notes": [
            {
                "id": str(note.id),
                "note": note.note,
                "created_at": note.created_at
            }
            for note in notes
        ],
        "invoices": []
    }


@router.post("/", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
def create_customer(
    client_in: ClientCreate,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(require_management)
):
    repo = CustomerRepository(db, tenant_id=tenant_id)
    new_client = Client(
        tenant_id=tenant_id,
        name=client_in.name,
        email=client_in.email,
        phone=client_in.phone,
        address=client_in.address
    )
    return repo.create(new_client)


@router.post("/{client_id}/notes")
def create_customer_note(
    client_id: UUID,
    payload: CustomerNoteCreate,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(require_management)
):
    repo = CustomerRepository(db, tenant_id=tenant_id)
    client = repo.get_by_id(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Customer not found")

    note = CustomerNote(
        tenant_id=tenant_id,
        client_id=client_id,
        user_id=current_user.id,
        note=payload.note
    )
    db.add(note)
    db.commit()
    db.refresh(note)

    return {
        "id": str(note.id),
        "note": note.note,
        "created_at": note.created_at
    }


@router.put("/{client_id}", response_model=ClientResponse)
def update_customer(
    client_id: UUID,
    client_in: ClientUpdate,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(require_management)
):
    repo = CustomerRepository(db, tenant_id=tenant_id)
    client = repo.get_by_id(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Customer not found")

    update_data = client_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(client, field, value)

    db.commit()
    db.refresh(client)
    return client


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    client_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(require_admin)
):
    repo = CustomerRepository(db, tenant_id=tenant_id)
    client = repo.get_by_id(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Customer not found")

    db.delete(client)
    db.commit()
    return None
