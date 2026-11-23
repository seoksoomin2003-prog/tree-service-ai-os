from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from app.services.ai_risk import AIRiskAssessmentService, AIResponseSchema
from app.middleware.tenant import get_tenant_id
from app.core.auth import get_current_user
from app.core.config import settings
from app.models.domain import User
from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from uuid import UUID
import io

router = APIRouter()

class RiskRequestPayload(BaseModel):
    image_url: Optional[str] = None
    image_urls: Optional[List[str]] = None
    text_description: Optional[str] = None
    pdf_text: Optional[str] = None
    species: Optional[str] = "ArborAI Visual Auto-Detect"
    location: Optional[str] = "Site Inspection"
    locale: Optional[str] = "en-US"

@router.post("/upload-document")
async def upload_document(
    file: UploadFile = File(...),
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    content = await file.read()
    filename = file.filename or "uploaded_document.pdf"
    extracted_text = ""

    # Check file extension or content type
    if filename.lower().endswith(".pdf"):
        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(io.BytesIO(content))
            pages_text = [page.extract_text() or "" for page in reader.pages]
            extracted_text = "\n".join(pages_text).strip()
        except Exception:
            extracted_text = content.decode("utf-8", errors="ignore")
    else:
        extracted_text = content.decode("utf-8", errors="ignore")

    if not extracted_text.strip():
        extracted_text = f"ISA Arborist Document ({filename}): Visual inspection report and site hazards uploaded."

    return {
        "filename": filename,
        "content_type": file.content_type,
        "file_size_bytes": len(content),
        "extracted_text": extracted_text[:4000]
    }

@router.post("/analyze", response_model=AIResponseSchema)
async def analyze_tree_site(
    payload: RiskRequestPayload,
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    has_image = bool(payload.image_url or (payload.image_urls and len(payload.image_urls) > 0))
    has_text = bool(payload.text_description and payload.text_description.strip())
    has_pdf = bool(payload.pdf_text and payload.pdf_text.strip())
    
    if not (has_image or has_text or has_pdf):
        raise HTTPException(
            status_code=400,
            detail="At least one input modality (Photo, Text Description, or PDF Document) is required."
        )

    service = AIRiskAssessmentService(api_key=settings.GEMINI_API_KEY)
    try:
        result = await service.analyze_tree(
            image_url=payload.image_url,
            image_urls=payload.image_urls,
            text_description=payload.text_description,
            pdf_text=payload.pdf_text,
            species=payload.species,
            location=payload.location,
            locale=payload.locale or "en-US"
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Engine analysis error: {str(e)}")
