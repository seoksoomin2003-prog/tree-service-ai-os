from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.middleware.tenant import get_tenant_id
from app.core.auth import get_current_user
from app.repositories.quote import QuoteRepository
from app.repositories.job import JobRepository
from app.schemas.domain import QuoteCreate, QuoteUpdate, QuoteResponse
from app.models.domain import Quote, User
from uuid import UUID
from typing import List

router = APIRouter()


@router.get("/", response_model=List[QuoteResponse])
def read_quotes(
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    repo = QuoteRepository(db, tenant_id=tenant_id)
    return repo.get_all()


@router.get("/{quote_id}", response_model=QuoteResponse)
def read_quote(
    quote_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    repo = QuoteRepository(db, tenant_id=tenant_id)
    quote = repo.get_by_id(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")
    return quote


@router.post("/", response_model=QuoteResponse, status_code=status.HTTP_201_CREATED)
def create_quote(
    quote_in: QuoteCreate,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    repo = QuoteRepository(db, tenant_id=tenant_id)
    quote = Quote(
        tenant_id=tenant_id,
        job_id=quote_in.job_id,
        base_cost=quote_in.base_cost,
        hazard_premium=quote_in.hazard_premium,
        total_estimated=quote_in.total_estimated,
        status=quote_in.status,
        pdf_url=quote_in.pdf_url
    )
    return repo.create(quote)


@router.put("/{quote_id}", response_model=QuoteResponse)
def update_quote(
    quote_id: UUID,
    quote_in: QuoteUpdate,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    repo = QuoteRepository(db, tenant_id=tenant_id)
    quote = repo.get_by_id(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")

    update_data = quote_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(quote, field, value)

    db.commit()
    db.refresh(quote)
    return quote


@router.post("/{quote_id}/convert", response_model=QuoteResponse)
def convert_quote_to_job(
    quote_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    repo = QuoteRepository(db, tenant_id=tenant_id)
    quote = repo.get_by_id(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")

    job_repo = JobRepository(db, tenant_id=tenant_id)
    job = job_repo.get_by_id(quote.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Associated Job not found")

    quote.status = "approved"
    job.status = "scheduled"
    db.commit()
    db.refresh(quote)
    return quote


@router.post("/{quote_id}/generate_pdf", response_model=QuoteResponse)
def generate_quote_pdf(
    quote_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    repo = QuoteRepository(db, tenant_id=tenant_id)
    quote = repo.get_by_id(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")

    from app.services.pdf_service import pdf_service
    from app.models.domain import Tenant, Client
    import tempfile
    import os

    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    job = JobRepository(db, tenant_id=tenant_id).get_by_id(quote.job_id)
    customer = db.query(Client).filter(Client.id == job.client_id).first() if job else None

    quote_data = {
        "id": quote.id,
        "base_cost": quote.base_cost,
        "hazard_premium": quote.hazard_premium,
        "total_estimated": quote.total_estimated
    }

    tenant_data = {
        "name": tenant.name if tenant else "ArborAI",
        "address": tenant.address if tenant and tenant.address else "123 Arbor Way, Forestry City, FC 90210",
        "email": tenant.email if tenant and tenant.email else "contact@arborai.com",
        "phone": tenant.phone if tenant and tenant.phone else "(555) 123-4567"
    }

    customer_data = {
        "name": customer.name if customer else "Customer",
        "address": customer.address if customer else "",
        "email": customer.email if customer else "",
        "phone": customer.phone if customer else ""
    }

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
      output_path = tmp.name

    pdf_service.generate_quote_pdf(quote_data, tenant_data, customer_data, output_path)
    quote.pdf_url = f"https://storage.arborai.com/quotes/{tenant_id}/{quote_id}.pdf"

    db.commit()
    db.refresh(quote)

    try:
        os.remove(output_path)
    except OSError:
        pass

    return quote
