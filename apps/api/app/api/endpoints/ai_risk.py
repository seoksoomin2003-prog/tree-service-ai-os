from fastapi import APIRouter, Depends, HTTPException
from app.services.ai_risk import AIRiskAssessmentService, AIResponseSchema
from app.middleware.tenant import get_tenant_id
from app.core.auth import get_current_user
from app.models.domain import User
from pydantic import BaseModel, HttpUrl
from uuid import UUID

router = APIRouter()

class RiskRequestPayload(BaseModel):
    image_url: HttpUrl
    species: str
    location: str

@router.post("/analyze", response_model=AIResponseSchema)
async def analyze_tree_site(
    payload: RiskRequestPayload,
    tenant_id: UUID = Depends(get_tenant_id),
    current_user: User = Depends(get_current_user)
):
    # In production, pull the API keys securely from the tenant config database
    service = AIRiskAssessmentService(api_key="mock_key")
    try:
        result = await service.analyze_tree(
            image_url=str(payload.image_url),
            species=payload.species,
            location=payload.location
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Engine analysis error: {str(e)}")
