import httpx
from typing import Dict, Any, List
from pydantic import BaseModel

class DraftQuote(BaseModel):
    base_cost: float
    hazard_premium: float
    total_estimated_usd: float

class AIResponseSchema(BaseModel):
    risk_score: float
    estimated_height_meters: float
    removal_difficulty: str
    safety_recommendations: List[str]
    draft_quote: DraftQuote

class AIRiskAssessmentService:
    def __init__(self, api_key: str = "mock_key"):
        self.api_key = api_key
        self.endpoint = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

    async def analyze_tree(
        self, 
        image_url: str, 
        species: str, 
        location: str
    ) -> AIResponseSchema:
        # Structured system prompt
        system_prompt = (
            "You are an expert ISA-certified arborist. Analyze the tree image and metadata. "
            "Return a JSON block matching this exact structure: "
            '{"risk_score": float, "estimated_height_meters": float, "removal_difficulty": "Low"|"Medium"|"High", '
            '"safety_recommendations": [string], "draft_quote": {"base_cost": float, "hazard_premium": float, "total_estimated_usd": float}}'
        )

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": f"Species: {species}. Location Context: {location}."},
                        {"text": f"Analyze image available at URL: {image_url}"}
                    ]
                }
            ],
            "systemInstruction": {
                "parts": [{"text": system_prompt}]
            },
            "generationConfig": {
                "responseMimeType": "application/json"
            }
        }

        # For demo/mock environments, return simulated analysis matching the schema structure
        if self.api_key == "mock_key" or "mock" in self.api_key:
            return AIResponseSchema(
                risk_score=7.4,
                estimated_height_meters=14.5,
                removal_difficulty="High",
                safety_recommendations=[
                    "High voltage line warning: Powerline is less than 3m from canopy.",
                    "Ensure ground anchors are secured before starting trimming.",
                    "Rigging ropes required due to close house fence proximity."
                ],
                draft_quote=DraftQuote(
                    base_cost=1200.00,
                    hazard_premium=350.00,
                    total_estimated_usd=1550.00
                )
            )

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.endpoint}?key={self.api_key}",
                json=payload,
                timeout=15.0
            )
            if response.status_code != 200:
                raise Exception(f"Gemini API request failed: {response.text}")
                
            data = response.json()
            # Extract structured response block from API
            json_text = data["candidates"][0]["content"]["parts"][0]["text"]
            return AIResponseSchema.model_validate_json(json_text)
