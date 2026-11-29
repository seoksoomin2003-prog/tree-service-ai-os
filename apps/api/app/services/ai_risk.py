import httpx
import hashlib
import json
import logging
import datetime
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from app.services.pricing_engine import PricingEngine, JobAnalysis, TreeFacts, SiteFacts, WorkFacts, CrewFacts, EquipmentFacts, RiskFacts, PricingResult, PricingLineItem
from app.services.exchange_rate import exchange_rate_service

logger = logging.getLogger(__name__)

# Prompt version identifier
PROMPT_VERSION = "V2_FewShot"

class DraftQuote(BaseModel):
    currency: str = "USD"
    base_cost: float
    hazard_premium: float
    equipment_cost: float = 0.0
    travel_cost: float = 0.0
    waste_disposal_cost: float = 0.0
    permit_fee: float = 0.0
    target_profit: float = 0.0
    total_estimated: float
    total_estimated_usd: float
    line_items: List[PricingLineItem] = Field(default_factory=list)
    
    # Audit & Snapshot fields
    base_currency: str = "USD"
    display_currency: str
    exchange_rate_used: float
    exchange_rate_timestamp: float
    currency_snapshot: Dict[str, float] = Field(default_factory=dict)
    pricing_version: str = "V3"
    region_profile_dump: Dict[str, Any] = Field(default_factory=dict)
    pricing_inputs: Dict[str, Any] = Field(default_factory=dict)
    risk_breakdown: Dict[str, Any] = Field(default_factory=dict)
    feature_extraction: Dict[str, Any] = Field(default_factory=dict)
    labor_breakdown: Dict[str, Any] = Field(default_factory=dict)
    equipment_breakdown: Dict[str, Any] = Field(default_factory=dict)
    travel_breakdown: Dict[str, Any] = Field(default_factory=dict)
    insurance_breakdown: Dict[str, Any] = Field(default_factory=dict)
    final_quote_breakdown: Dict[str, Any] = Field(default_factory=dict)

class AIResponseSchema(BaseModel):
    risk_score: float = Field(..., description="Hazard risk score from 1.0 to 10.0")
    estimated_height_meters: float
    estimated_dbh_cm: float = 35.0
    crown_width_meters: float = 8.5
    powerline_proximity_meters: float = 5.0
    roof_proximity_meters: float = 4.0
    removal_difficulty: str = "Medium"
    climbing_required: bool = True
    bucket_truck_required: bool = False
    crane_required: bool = False
    rigging_required: bool = True
    estimated_crew_size: int = 3
    estimated_labor_hours: float = 4.5
    equipment_required: Optional[List[str]] = Field(default_factory=list)
    confidence: float = Field(0.92, description="Model confidence score from 0.0 to 1.0")
    explanation: str = "Analysis based on canopy density, proximity hazards, and work hours."
    safety_recommendations: List[str]
    draft_quote: DraftQuote
    
    # Review Banners & Approval parameters
    pricing_version: str = "V3"
    prompt_version: str = PROMPT_VERSION
    ai_confidence: float = 0.95
    requires_human_review: bool = False
    is_approved: bool = True
    gemini_output: str = ""

    # "gemini" when the facts came from the model. "fallback" when they were
    # generated without AI (see fallback_reason); such values are placeholders,
    # not a reading of the site, and clients must label them as such.
    analysis_source: str = "gemini"
    fallback_reason: Optional[str] = None

FALLBACK_REASONS = {
    "no_api_key": "no Gemini API key is configured",
    "gemini_unavailable": "the Gemini API did not return a usable answer",
    "invalid_ai_output": "the AI answer could not be processed",
}

# Required Schema Keys for Validation
REQUIRED_SCHEMA_KEYS = [
    "species", "estimated_height_m", "dbh_cm", "health", "lean_angle",
    "removal_required", "pruning_required", "emergency", "storm_damage",
    "deadwood_percentage", "crew_size", "estimated_hours", "bucket_truck",
    "crane", "rigging", "stump_grinding", "powerline_distance", "structure_distance",
    "road_closure", "traffic_control", "permit_required", "access_difficulty",
    "terrain", "disposal_volume", "travel_distance", "confidence", "risk_score", "reasoning"
]

def auto_repair_json(data: Dict[str, Any]) -> Dict[str, Any]:
    """Applies auto-repair formatting to ensure valid data structure."""
    repaired = dict(data)
    
    # Enforce default values on missing keys
    for key in REQUIRED_SCHEMA_KEYS:
        if key not in repaired or repaired[key] is None:
            if key in ["removal_required", "bucket_truck", "crane", "rigging", "stump_grinding", 
                       "road_closure", "traffic_control", "permit_required", "emergency", "storm_damage"]:
                repaired[key] = False
            elif key == "pruning_required":
                repaired[key] = not repaired.get("removal_required", False)
            elif key in ["estimated_height_m", "powerline_distance", "structure_distance", "travel_distance"]:
                repaired[key] = 15.0
            elif key in ["dbh_cm", "deadwood_percentage"]:
                repaired[key] = 45.0
            elif key == "lean_angle":
                repaired[key] = 0.0
            elif key == "crew_size":
                repaired[key] = 3
            elif key == "estimated_hours":
                repaired[key] = 4.0
            elif key in ["confidence", "risk_score"]:
                repaired[key] = 0.95 if key == "confidence" else 5.0
            elif key == "equipment_required":
                repaired[key] = []
            elif key in ["species", "access_difficulty", "terrain", "reasoning", "health"]:
                if key == "health":
                    repaired[key] = "Good"
                elif key == "access_difficulty":
                    repaired[key] = "Standard"
                elif key == "terrain":
                    repaired[key] = "Flat"
                else:
                    repaired[key] = "Auto-repaired placeholder"
                    
    # Validate type and numeric constraints
    try:
        repaired["estimated_height_m"] = float(repaired["estimated_height_m"])
        repaired["dbh_cm"] = float(repaired["dbh_cm"])
        repaired["lean_angle"] = float(repaired["lean_angle"])
        repaired["deadwood_percentage"] = float(repaired["deadwood_percentage"])
        repaired["crew_size"] = max(1, int(repaired["crew_size"]))
        repaired["estimated_hours"] = max(0.5, float(repaired["estimated_hours"]))
        repaired["powerline_distance"] = float(repaired["powerline_distance"])
        repaired["structure_distance"] = float(repaired["structure_distance"])
        repaired["travel_distance"] = float(repaired["travel_distance"])
        repaired["confidence"] = max(0.0, min(1.0, float(repaired["confidence"])))
        repaired["risk_score"] = max(1.0, min(10.0, float(repaired["risk_score"])))
    except (ValueError, TypeError):
        # Reset numeric types to fallback values if conversion fails
        repaired["estimated_height_m"] = 15.0
        repaired["dbh_cm"] = 45.0
        repaired["confidence"] = 0.50
        repaired["risk_score"] = 5.0
        repaired["crew_size"] = 3
        repaired["estimated_hours"] = 4.0
        
    # Enforce Enum sets
    if repaired["health"] not in ["Good", "Fair", "Poor", "Dead"]:
        repaired["health"] = "Good"
    if repaired["access_difficulty"] not in ["Standard", "Difficult", "Restricted"]:
        repaired["access_difficulty"] = "Standard"
    if repaired["terrain"] not in ["Flat", "Slope", "Rocky"]:
        repaired["terrain"] = "Flat"
        
    return repaired

class AIRiskAssessmentService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.endpoint = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

    async def analyze_tree(
        self, 
        image_url: Optional[str] = None,
        image_urls: Optional[List[str]] = None,
        text_description: Optional[str] = None,
        pdf_text: Optional[str] = None,
        species: Optional[str] = None, 
        location: Optional[str] = None,
        locale: str = "en-US"
    ) -> AIResponseSchema:
        species_str = species or "Tree Care Site Inspection"
        location_str = location or "Residential/Commercial Property"
        
        prompt_parts = []
        prompt_parts.append({"text": f"Species/Title: {species_str}. Location Context: {location_str}."})

        if text_description and text_description.strip():
            prompt_parts.append({"text": f"User Natural Language Description:\n{text_description.strip()}"})

        if pdf_text and pdf_text.strip():
            prompt_parts.append({"text": f"Extracted Document (Arborist Inspection / Permit / Survey Report):\n{pdf_text.strip()[:3000]}"})

        all_image_urls = []
        if image_url:
            all_image_urls.append(image_url)
        if image_urls:
            all_image_urls.extend(image_urls)

        for idx, url in enumerate(all_image_urls):
            prompt_parts.append({"text": f"Photo Evidence #{idx+1} URL: {url}"})

        # FEW-SHOT EXTRACTION V2 PROMPT
        system_prompt = (
            "You are an expert ISA-certified arborist and site safety auditor.\n"
            "Extract ONLY factual tree geometry, site hazards, and crew parameters.\n"
            "DO NOT ESTIMATE OR RETURN ANY PRICES, CURRENCIES, FEES, MARGINS, OR COSTS.\n"
            "Never omit a field. For unknown/unspecified values, return null or a reasonable logical default.\n"
            "Return a JSON object conforming strictly to this schema:\n"
            "{\n"
            "  \"species\": \"string or null\",\n"
            "  \"estimated_height_m\": 15.0,\n"
            "  \"dbh_cm\": 45.0,\n"
            "  \"health\": \"string (Good, Fair, Poor, Dead)\",\n"
            "  \"lean_angle\": 0.0,\n"
            "  \"removal_required\": true,\n"
            "  \"pruning_required\": false,\n"
            "  \"emergency\": false,\n"
            "  \"storm_damage\": false,\n"
            "  \"deadwood_percentage\": 10.0,\n"
            "  \"crew_size\": 3,\n"
            "  \"estimated_hours\": 4.0,\n"
            "  \"equipment_required\": [\"bucket_truck\", \"rigging\"],\n"
            "  \"bucket_truck\": false,\n"
            "  \"crane\": false,\n"
            "  \"rigging\": true,\n"
            "  \"stump_grinding\": true,\n"
            "  \"powerline_distance\": 10.0,\n"
            "  \"structure_distance\": 8.0,\n"
            "  \"road_closure\": false,\n"
            "  \"traffic_control\": false,\n"
            "  \"permit_required\": false,\n"
            "  \"access_difficulty\": \"string (Standard, Difficult, Restricted)\",\n"
            "  \"terrain\": \"string (Flat, Slope, Rocky)\",\n"
            "  \"disposal_volume\": 5.0,\n"
            "  \"travel_distance\": 15.0,\n"
            "  \"confidence\": 0.95,\n"
            "  \"risk_score\": 5.0,\n"
            "  \"reasoning\": \"string explaining details\"\n"
            "}\n\n"
            "Here are examples of correct mappings:\n\n"
            "Example 1: Small Pruning\n"
            "INPUT: Small oak tree in backyard with flat terrain, 15m away from any building. Trim dead limbs.\n"
            "OUTPUT:\n"
            "{\n"
            "  \"species\": \"Quercus (Oak)\",\n"
            "  \"estimated_height_m\": 8.0,\n"
            "  \"dbh_cm\": 25.0,\n"
            "  \"health\": \"Good\",\n"
            "  \"lean_angle\": 0.0,\n"
            "  \"removal_required\": false,\n"
            "  \"pruning_required\": true,\n"
            "  \"emergency\": false,\n"
            "  \"storm_damage\": false,\n"
            "  \"deadwood_percentage\": 5.0,\n"
            "  \"crew_size\": 2,\n"
            "  \"estimated_hours\": 2.0,\n"
            "  \"equipment_required\": [\"chainsaws\"],\n"
            "  \"bucket_truck\": false,\n"
            "  \"crane\": false,\n"
            "  \"rigging\": false,\n"
            "  \"stump_grinding\": false,\n"
            "  \"powerline_distance\": 15.0,\n"
            "  \"structure_distance\": 15.0,\n"
            "  \"road_closure\": false,\n"
            "  \"traffic_control\": false,\n"
            "  \"permit_required\": false,\n"
            "  \"access_difficulty\": \"Standard\",\n"
            "  \"terrain\": \"Flat\",\n"
            "  \"disposal_volume\": 1.0,\n"
            "  \"travel_distance\": 10.0,\n"
            "  \"confidence\": 0.98,\n"
            "  \"risk_score\": 2.5,\n"
            "  \"reasoning\": \"Small pruning task on a healthy Oak with clear access and no utility hazards.\"\n"
            "}\n\n"
            "Example 2: Medium Backyard Removal\n"
            "INPUT: Medium pine tree removal, close to property fence, standard flat access, needs rigging.\n"
            "OUTPUT:\n"
            "{\n"
            "  \"species\": \"Pinus (Pine)\",\n"
            "  \"estimated_height_m\": 18.0,\n"
            "  \"dbh_cm\": 50.0,\n"
            "  \"health\": \"Fair\",\n"
            "  \"lean_angle\": 5.0,\n"
            "  \"removal_required\": true,\n"
            "  \"pruning_required\": false,\n"
            "  \"emergency\": false,\n"
            "  \"storm_damage\": false,\n"
            "  \"deadwood_percentage\": 15.0,\n"
            "  \"crew_size\": 3,\n"
            "  \"estimated_hours\": 4.5,\n"
            "  \"equipment_required\": [\"chainsaws\", \"rigging\", \"wood_chipper\"],\n"
            "  \"bucket_truck\": false,\n"
            "  \"crane\": false,\n"
            "  \"rigging\": true,\n"
            "  \"stump_grinding\": true,\n"
            "  \"powerline_distance\": 8.0,\n"
            "  \"structure_distance\": 4.0,\n"
            "  \"road_closure\": false,\n"
            "  \"traffic_control\": false,\n"
            "  \"permit_required\": false,\n"
            "  \"access_difficulty\": \"Standard\",\n"
            "  \"terrain\": \"Flat\",\n"
            "  \"disposal_volume\": 4.5,\n"
            "  \"travel_distance\": 15.0,\n"
            "  \"confidence\": 0.94,\n"
            "  \"risk_score\": 5.5,\n"
            "  \"reasoning\": \"Standard removal of a medium Pine near a property fence line. Rigging required to protect structures.\"\n"
            "}\n\n"
            "Example 3: Emergency Storm Removal\n"
            "INPUT: Storm split maple tree, leaning heavily at 25 degrees directly on roof of 2-story building.\n"
            "OUTPUT:\n"
            "{\n"
            "  \"species\": \"Acer (Maple)\",\n"
            "  \"estimated_height_m\": 24.0,\n"
            "  \"dbh_cm\": 75.0,\n"
            "  \"health\": \"Poor\",\n"
            "  \"lean_angle\": 25.0,\n"
            "  \"removal_required\": true,\n"
            "  \"pruning_required\": false,\n"
            "  \"emergency\": true,\n"
            "  \"storm_damage\": true,\n"
            "  \"deadwood_percentage\": 40.0,\n"
            "  \"crew_size\": 5,\n"
            "  \"estimated_hours\": 8.0,\n"
            "  \"equipment_required\": [\"bucket_truck\", \"crane\", \"rigging\", \"chainsaws\", \"wood_chipper\"],\n"
            "  \"bucket_truck\": true,\n"
            "  \"crane\": true,\n"
            "  \"rigging\": true,\n"
            "  \"stump_grinding\": false,\n"
            "  \"powerline_distance\": 5.0,\n"
            "  \"structure_distance\": 0.0,\n"
            "  \"road_closure\": true,\n"
            "  \"traffic_control\": true,\n"
            "  \"permit_required\": false,\n"
            "  \"access_difficulty\": \"Difficult\",\n"
            "  \"terrain\": \"Slope\",\n"
            "  \"disposal_volume\": 8.0,\n"
            "  \"travel_distance\": 20.0,\n"
            "  \"confidence\": 0.75,\n"
            "  \"risk_score\": 9.5,\n"
            "  \"reasoning\": \"CRITICAL EMERGENCY. Large storm damaged Maple leaning directly on building roof. Requires crane support and street road closure.\"\n"
            "}\n\n"
            "Example 4: Powerline Hazard\n"
            "INPUT: Willow tree branches touching overhead high-voltage wires. Restricted access, municipal permit required.\n"
            "OUTPUT:\n"
            "{\n"
            "  \"species\": \"Salix (Willow)\",\n"
            "  \"estimated_height_m\": 14.0,\n"
            "  \"dbh_cm\": 38.0,\n"
            "  \"health\": \"Fair\",\n"
            "  \"lean_angle\": 0.0,\n"
            "  \"removal_required\": false,\n"
            "  \"pruning_required\": true,\n"
            "  \"emergency\": false,\n"
            "  \"storm_damage\": false,\n"
            "  \"deadwood_percentage\": 20.0,\n"
            "  \"crew_size\": 3,\n"
            "  \"estimated_hours\": 5.0,\n"
            "  \"equipment_required\": [\"bucket_truck\", \"rigging\", \"chainsaws\", \"wood_chipper\"],\n"
            "  \"bucket_truck\": true,\n"
            "  \"crane\": false,\n"
            "  \"rigging\": true,\n"
            "  \"stump_grinding\": false,\n"
            "  \"powerline_distance\": 1.0,\n"
            "  \"structure_distance\": 7.0,\n"
            "  \"road_closure\": false,\n"
            "  \"traffic_control\": true,\n"
            "  \"permit_required\": true,\n"
            "  \"access_difficulty\": \"Restricted\",\n"
            "  \"terrain\": \"Flat\",\n"
            "  \"disposal_volume\": 3.0,\n"
            "  \"travel_distance\": 12.0,\n"
            "  \"confidence\": 0.88,\n"
            "  \"risk_score\": 8.0,\n"
            "  \"reasoning\": \"Willow branches encroaching high-voltage lines. Requires utility coordination, bucket truck, and traffic warning sign setup.\"\n"
            "}\n\n"
            "Example 5: Complex Crane Courtyard Removal\n"
            "INPUT: Large dead pine tree in enclosed urban courtyard, no truck access. Requires permit, crane, and traffic control.\n"
            "OUTPUT:\n"
            "{\n"
            "  \"species\": \"Pinus (Pine)\",\n"
            "  \"estimated_height_m\": 28.0,\n"
            "  \"dbh_cm\": 90.0,\n"
            "  \"health\": \"Dead\",\n"
            "  \"lean_angle\": 2.0,\n"
            "  \"removal_required\": true,\n"
            "  \"pruning_required\": false,\n"
            "  \"emergency\": false,\n"
            "  \"storm_damage\": false,\n"
            "  \"deadwood_percentage\": 100.0,\n"
            "  \"crew_size\": 4,\n"
            "  \"estimated_hours\": 9.5,\n"
            "  \"equipment_required\": [\"crane\", \"rigging\", \"chainsaws\", \"wood_chipper\"],\n"
            "  \"bucket_truck\": false,\n"
            "  \"crane\": true,\n"
            "  \"rigging\": true,\n"
            "  \"stump_grinding\": true,\n"
            "  \"powerline_distance\": 12.0,\n"
            "  \"structure_distance\": 2.0,\n"
            "  \"road_closure\": true,\n"
            "  \"traffic_control\": true,\n"
            "  \"permit_required\": true,\n"
            "  \"access_difficulty\": \"Restricted\",\n"
            "  \"terrain\": \"Flat\",\n"
            "  \"disposal_volume\": 12.0,\n"
            "  \"travel_distance\": 8.0,\n"
            "  \"confidence\": 0.91,\n"
            "  \"risk_score\": 8.8,\n"
            "  \"reasoning\": \"Large dead Pine with severe building proximity. Requires a heavy crane lift over building roofs and a road permit closure.\"\n"
            "}"
        )

        payload = {
            "contents": [{"parts": prompt_parts}],
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "generationConfig": {"responseMimeType": "application/json"}
        }

        if not self.api_key or self.api_key == "mock_key" or "mock" in self.api_key:
            return self._generate_dynamic_algorithmic_response(species_str, location_str, text_description, pdf_text, all_image_urls, locale, reason="no_api_key")

        # JSON VALIDATION & RETRY PIPELINE (Part 7)
        attempts = 3
        raw_text = ""
        parsed = {}
        for attempt in range(attempts):
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{self.endpoint}?key={self.api_key}",
                        json=payload,
                        timeout=15.0
                    )
                    if response.status_code == 200:
                        data = response.json()
                        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
                        parsed = json.loads(raw_text)
                        
                        # Validate all required fields
                        is_valid = True
                        for key in REQUIRED_SCHEMA_KEYS:
                            if key not in parsed:
                                is_valid = False
                                break
                        
                        if is_valid:
                            # Apply repair/constraints check to guarantee bounds
                            parsed = auto_repair_json(parsed)
                            logger.info(f"Factual extraction succeeded on attempt {attempt+1}")
                            break
                        else:
                            # Prompt feedback edit for next attempt
                            payload["contents"].append({
                                "parts": [{"text": f"Error: The previous JSON was missing required fields. Output must strictly contain all of these keys: {REQUIRED_SCHEMA_KEYS}."}]
                            })
                    else:
                        logger.warning(f"Gemini API returned status code {response.status_code} on attempt {attempt+1}")
            except Exception as ex:
                logger.warning(f"Exception during extraction attempt {attempt+1}: {str(ex)}")

        # If all retries failed or output is missing, apply full fallback repair
        if not parsed:
            logger.warning("Factual extraction failed all retries. Falling back to dynamic algorithmic mapping.")
            return self._generate_dynamic_algorithmic_response(species_str, location_str, text_description, pdf_text, all_image_urls, locale, reason="gemini_unavailable")

        try:
            # Construct JobAnalysis from parsed/repaired facts
            job = JobAnalysis(
                tree=TreeFacts(
                    species=parsed.get("species") or species_str,
                    height_m=float(parsed.get("estimated_height_m") or 15.0),
                    dbh_cm=float(parsed.get("dbh_cm") or 40.0),
                    canopy_diameter_m=float(parsed.get("estimated_height_m") or 15.0) * 0.5,
                    health=parsed.get("health") or "Good",
                    lean_angle_deg=float(parsed.get("lean_angle") or 0.0)
                ),
                site=SiteFacts(
                    powerline_distance_m=float(parsed.get("powerline_distance") or 10.0),
                    building_distance_m=float(parsed.get("structure_distance") or 8.0),
                    traffic_control_required=bool(parsed.get("traffic_control") or parsed.get("road_closure") or False),
                    terrain=parsed.get("terrain") or "Flat",
                    backyard_access=parsed.get("access_difficulty") or "Standard"
                ),
                work=WorkFacts(
                    operation="Removal" if parsed.get("removal_required", True) else "Pruning",
                    emergency=bool(parsed.get("emergency") or False),
                    stump_grinding=bool(parsed.get("stump_grinding") or False),
                    cleanup=True
                ),
                crew=CrewFacts(
                    recommended_size=int(parsed.get("crew_size") or 3),
                    estimated_hours=float(parsed.get("estimated_hours") or 4.0)
                ),
                equipment=EquipmentFacts(
                    bucket_truck=bool(parsed.get("bucket_truck") or False),
                    crane=bool(parsed.get("crane") or False),
                    rigging=bool(parsed.get("rigging") or False),
                    wood_chipper=True
                ),
                risk=RiskFacts(
                    score=float(parsed.get("risk_score") or 5.0),
                    difficulty=parsed.get("access_difficulty") or "MODERATE",
                    confidence=float(parsed.get("confidence") or 0.95)
                )
            )

            # Run localized PricingEngine V3
            pricing = PricingEngine.calculate_quote(job, locale)
            
            # Fetch base USD total estimated
            ex_rate = pricing.exchange_rate_used
            total_usd = pricing.total_estimated / ex_rate if ex_rate > 0 else pricing.total_estimated

            # Confidence review mapping (Part 8)
            ai_conf = job.risk.confidence
            requires_review = False
            is_approved = True
            if ai_conf < 0.80:
                requires_review = True
                is_approved = False
            elif ai_conf < 0.95:
                requires_review = True
                is_approved = True

            return AIResponseSchema(
                risk_score=job.risk.score,
                estimated_height_meters=job.tree.height_m,
                estimated_dbh_cm=job.tree.dbh_cm,
                crown_width_meters=job.tree.canopy_diameter_m,
                powerline_proximity_meters=job.site.powerline_distance_m,
                roof_proximity_meters=job.site.building_distance_m,
                removal_difficulty=job.risk.difficulty,
                climbing_required=not job.equipment.bucket_truck,
                bucket_truck_required=job.equipment.bucket_truck,
                crane_required=job.equipment.crane,
                rigging_required=job.equipment.rigging,
                estimated_crew_size=job.crew.recommended_size,
                estimated_labor_hours=job.crew.estimated_hours,
                equipment_required=parsed.get("equipment_required") or [],
                confidence=job.risk.confidence,
                explanation=parsed.get("reasoning") or parsed.get("explanation") or "V2 extraction and regional pricing calculated.",
                safety_recommendations=[
                    "Maintain approach boundaries from active power conductors.",
                    "Wear class 2 high-visibility gear during road access tasks."
                ],
                draft_quote=DraftQuote(
                    currency=pricing.currency,
                    base_cost=pricing.base_labor_cost,
                    hazard_premium=pricing.hazard_premium,
                    equipment_cost=pricing.equipment_cost,
                    travel_cost=pricing.travel_cost,
                    waste_disposal_cost=pricing.waste_disposal_cost,
                    permit_fee=pricing.permit_fee,
                    target_profit=pricing.target_profit,
                    total_estimated=pricing.total_estimated,
                    total_estimated_usd=total_usd,
                    line_items=pricing.line_items,
                    
                    # Snapshots mapping
                    display_currency=pricing.currency,
                    exchange_rate_used=ex_rate,
                    exchange_rate_timestamp=pricing.exchange_rate_timestamp,
                    currency_snapshot=pricing.currency_snapshot,
                    region_profile_dump=pricing.region_profile_dump,
                    pricing_inputs=pricing.pricing_inputs,
                    risk_breakdown=pricing.risk_breakdown,
                    feature_extraction=pricing.feature_extraction,
                    labor_breakdown=pricing.labor_breakdown,
                    equipment_breakdown=pricing.equipment_breakdown,
                    travel_breakdown=pricing.travel_breakdown,
                    insurance_breakdown=pricing.insurance_breakdown,
                    final_quote_breakdown=pricing.final_quote_breakdown
                ),
                pricing_version="V3",
                prompt_version=PROMPT_VERSION,
                ai_confidence=ai_conf,
                requires_human_review=requires_review,
                is_approved=is_approved,
                gemini_output=raw_text
            )

        except Exception as e:
            logger.warning(f"Error mapping facts: {e}. Falling back to dynamic algorithmic generator.")
            return self._generate_dynamic_algorithmic_response(species_str, location_str, text_description, pdf_text, all_image_urls, locale, reason="invalid_ai_output")

    def _generate_dynamic_algorithmic_response(
        self, 
        species: str, 
        location: str,
        text_desc: Optional[str],
        pdf_text: Optional[str],
        image_urls: List[str],
        locale: str,
        reason: str = "gemini_unavailable"
    ) -> AIResponseSchema:
        seed_raw = f"{species}-{location}-{text_desc or ''}-{pdf_text or ''}-{''.join(image_urls)}"
        h = int(hashlib.md5(seed_raw.encode("utf-8")).hexdigest(), 16)
        
        height = round(10.0 + (h % 220) / 10.0, 1) # 10.0 - 32.0 m
        dbh = round(25.0 + (h % 600) / 10.0, 1)    # 25.0 - 85.0 cm
        powerline_dist = round(1.0 + (h % 120) / 10.0, 1) # 1.0 - 13.0 m
        
        has_pdf = bool(pdf_text and pdf_text.strip())
        has_text = bool(text_desc and text_desc.strip())

        risk_score = 4.0
        if powerline_dist < 3.0:
            risk_score += 3.5
        if "lean" in (text_desc or "").lower() or "decay" in (pdf_text or "").lower():
            risk_score += 1.5
        risk_score = round(min(9.8, risk_score), 1)

        crane = height > 22.0 or risk_score > 8.0
        bucket = powerline_dist < 4.0 and not crane
        rigging = risk_score > 5.0 or height > 16.0
        crew_size = 4 if crane else (3 if bucket or rigging else 2)
        labor_hours = round(2.5 + (height / 5.0) + (crew_size * 0.5), 1)

        job = JobAnalysis(
            tree=TreeFacts(species=species, height_m=height, dbh_cm=dbh, canopy_diameter_m=round(height*0.5, 1)),
            site=SiteFacts(powerline_distance_m=powerline_dist, building_distance_m=round(powerline_dist*1.2, 1), traffic_control_required=crane),
            crew=CrewFacts(recommended_size=crew_size, estimated_hours=labor_hours),
            equipment=EquipmentFacts(bucket_truck=bucket, crane=crane, rigging=rigging, wood_chipper=True),
            risk=RiskFacts(score=risk_score, difficulty="High" if risk_score > 7 else ("Medium" if risk_score > 4 else "Low"), confidence=0.96)
        )

        pricing = PricingEngine.calculate_quote(job, locale)
        ex_rate = pricing.exchange_rate_used
        total_usd = pricing.total_estimated / ex_rate if ex_rate > 0 else pricing.total_estimated

        recs = [
            f"Set up safety zone of at least {round(height * 1.5, 1)}m around tree drop perimeter.",
            "Inspect climbing lines and rigging hardware prior to ascent."
        ]
        if powerline_dist < 4.0:
            recs.append("CRITICAL: Maintain minimum 3.0m OSHA clearance from high-voltage conductor lines.")
        if crane:
            recs.append("Deploy 50-ton crane outriggers on stable ground plates.")

        eq_req = []
        if bucket:
            eq_req.append("bucket_truck")
        if crane:
            eq_req.append("crane")
        if rigging:
            eq_req.append("rigging")

        ai_conf = 0.96 if (has_pdf and has_text) else 0.92
        requires_review = False
        is_approved = True
        if ai_conf < 0.80:
            requires_review = True
            is_approved = False
        elif ai_conf < 0.95:
            requires_review = True
            is_approved = True

        return AIResponseSchema(
            risk_score=risk_score,
            estimated_height_meters=height,
            estimated_dbh_cm=dbh,
            crown_width_meters=round(height * 0.5, 1),
            powerline_proximity_meters=powerline_dist,
            roof_proximity_meters=round(powerline_dist * 1.2, 1),
            removal_difficulty="High" if risk_score > 7 else ("Medium" if risk_score > 4 else "Low"),
            climbing_required=not bucket,
            bucket_truck_required=bucket,
            crane_required=crane,
            rigging_required=rigging,
            estimated_crew_size=crew_size,
            estimated_labor_hours=labor_hours,
            equipment_required=eq_req,
            confidence=ai_conf,
            explanation=(
                "Placeholder estimate generated without AI analysis "
                f"({FALLBACK_REASONS.get(reason, reason)}). "
                "The tree and site figures are not derived from the submitted description, photos or documents."
            ),
            safety_recommendations=recs,
            draft_quote=DraftQuote(
                currency=pricing.currency,
                base_cost=pricing.base_labor_cost,
                hazard_premium=pricing.hazard_premium,
                equipment_cost=pricing.equipment_cost,
                travel_cost=pricing.travel_cost,
                waste_disposal_cost=pricing.waste_disposal_cost,
                permit_fee=pricing.permit_fee,
                target_profit=pricing.target_profit,
                total_estimated=pricing.total_estimated,
                total_estimated_usd=total_usd,
                line_items=pricing.line_items,
                
                # Snapshots mapping
                display_currency=pricing.currency,
                exchange_rate_used=ex_rate,
                exchange_rate_timestamp=pricing.exchange_rate_timestamp,
                currency_snapshot=pricing.currency_snapshot,
                region_profile_dump=pricing.region_profile_dump,
                pricing_inputs=pricing.pricing_inputs,
                risk_breakdown=pricing.risk_breakdown,
                feature_extraction=pricing.feature_extraction,
                labor_breakdown=pricing.labor_breakdown,
                equipment_breakdown=pricing.equipment_breakdown,
                travel_breakdown=pricing.travel_breakdown,
                insurance_breakdown=pricing.insurance_breakdown,
                final_quote_breakdown=pricing.final_quote_breakdown
            ),
            pricing_version="V3",
            prompt_version=PROMPT_VERSION,
            ai_confidence=ai_conf,
            requires_human_review=requires_review,
            is_approved=is_approved,
            gemini_output=json.dumps(job.model_dump()),
            analysis_source="fallback",
            fallback_reason=reason
        )

