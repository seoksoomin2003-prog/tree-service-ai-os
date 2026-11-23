from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from app.services.exchange_rate import exchange_rate_service

class TreeFacts(BaseModel):
    species: str = "ArborAI Auto-Detect"
    height_m: float = 15.0
    dbh_cm: float = 45.0
    canopy_diameter_m: float = 10.0
    health: str = "Good"
    lean_angle_deg: float = 0.0

class SiteFacts(BaseModel):
    powerline_distance_m: float = 10.0
    building_distance_m: float = 8.0
    road_access: str = "Good"
    backyard_access: str = "Standard"
    terrain: str = "Flat"
    traffic_control_required: bool = False

class WorkFacts(BaseModel):
    operation: str = "Removal & Pruning"
    emergency: bool = False
    stump_grinding: bool = True
    cleanup: bool = True

class CrewFacts(BaseModel):
    recommended_size: int = 3
    estimated_hours: float = 4.0

class EquipmentFacts(BaseModel):
    bucket_truck: bool = False
    crane: bool = False
    rigging: bool = True
    wood_chipper: bool = True
    chainsaw_class: str = "Professional 70cc"
    lift_required: bool = False

class RiskFacts(BaseModel):
    score: float = 5.0
    difficulty: str = "MODERATE"
    confidence: float = 0.95

class JobAnalysis(BaseModel):
    tree: TreeFacts = Field(default_factory=TreeFacts)
    site: SiteFacts = Field(default_factory=SiteFacts)
    work: WorkFacts = Field(default_factory=WorkFacts)
    crew: CrewFacts = Field(default_factory=CrewFacts)
    equipment: EquipmentFacts = Field(default_factory=EquipmentFacts)
    risk: RiskFacts = Field(default_factory=RiskFacts)

class PricingLineItem(BaseModel):
    category: str
    description: str
    amount: float

class RegionProfile(BaseModel):
    currency: str
    labor_rate: float
    travel_fee: float
    fuel_cost: float = 3.50
    disposal_fee: float
    permit_fee: float
    insurance_loading: float = 0.05
    profit_margin: float
    emergency_premium: float = 500.0
    storm_premium: float = 400.0
    crane_premium: float = 800.0
    traffic_control_cost: float = 300.0
    road_closure_cost: float = 600.0
    tax_profile: Dict[str, float] = Field(default_factory=lambda: {"sales_tax": 0.0, "vat": 0.0})
    risk_multipliers: Dict[str, float] = Field(default_factory=lambda: {"Low": 1.0, "Medium": 1.25, "High": 1.5})
    equipment: Dict[str, float]

class PricingResult(BaseModel):
    currency: str
    base_labor_cost: float
    equipment_cost: float
    travel_cost: float
    hazard_premium: float
    waste_disposal_cost: float
    permit_fee: float
    target_profit: float
    total_estimated: float
    line_items: List[PricingLineItem]
    explainability: List[str]
    
    # Snapshot Audit Data Fields (Part 10)
    base_currency: str = "USD"
    display_currency: str
    exchange_rate_used: float
    exchange_rate_timestamp: float
    currency_snapshot: Dict[str, float]
    pricing_version: str = "V3"
    region_profile_dump: Dict[str, Any]
    pricing_inputs: Dict[str, Any]
    risk_breakdown: Dict[str, Any]
    feature_extraction: Dict[str, Any]
    labor_breakdown: Dict[str, Any]
    equipment_breakdown: Dict[str, Any]
    travel_breakdown: Dict[str, Any]
    insurance_breakdown: Dict[str, Any]
    final_quote_breakdown: Dict[str, Any]

REGIONAL_PROFILES: Dict[str, RegionProfile] = {
    "en-US": RegionProfile(
        currency="USD",
        labor_rate=95.0,
        travel_fee=85.0,
        fuel_cost=3.50,
        disposal_fee=140.0,
        permit_fee=75.0,
        profit_margin=0.22,
        equipment={"chainsaws": 45.0, "bucket": 250.0, "crane": 650.0, "chipper": 95.0, "rigging": 120.0}
    ),
    "en-CA": RegionProfile(
        currency="CAD",
        labor_rate=120.0,
        travel_fee=110.0,
        fuel_cost=1.45,
        disposal_fee=190.0,
        permit_fee=100.0,
        profit_margin=0.22,
        equipment={"chainsaws": 60.0, "bucket": 340.0, "crane": 880.0, "chipper": 130.0, "rigging": 160.0}
    ),
    "fr-FR": RegionProfile(
        currency="EUR",
        labor_rate=82.0,
        travel_fee=80.0,
        fuel_cost=1.75,
        disposal_fee=130.0,
        permit_fee=70.0,
        profit_margin=0.24,
        equipment={"chainsaws": 40.0, "bucket": 230.0, "crane": 600.0, "chipper": 85.0, "rigging": 110.0}
    ),
    "de-DE": RegionProfile(
        currency="EUR",
        labor_rate=84.0,
        travel_fee=80.0,
        fuel_cost=1.80,
        disposal_fee=130.0,
        permit_fee=70.0,
        profit_margin=0.24,
        equipment={"chainsaws": 40.0, "bucket": 230.0, "crane": 600.0, "chipper": 85.0, "rigging": 110.0}
    ),
    "es-ES": RegionProfile(
        currency="EUR",
        labor_rate=82.0,
        travel_fee=80.0,
        fuel_cost=1.65,
        disposal_fee=130.0,
        permit_fee=70.0,
        profit_margin=0.24,
        equipment={"chainsaws": 40.0, "bucket": 230.0, "crane": 600.0, "chipper": 85.0, "rigging": 110.0}
    ),
    "it-IT": RegionProfile(
        currency="EUR",
        labor_rate=82.0,
        travel_fee=80.0,
        fuel_cost=1.78,
        disposal_fee=130.0,
        permit_fee=70.0,
        profit_margin=0.24,
        equipment={"chainsaws": 40.0, "bucket": 230.0, "crane": 600.0, "chipper": 85.0, "rigging": 110.0}
    ),
    "nl-NL": RegionProfile(
        currency="EUR",
        labor_rate=82.0,
        travel_fee=80.0,
        fuel_cost=1.85,
        disposal_fee=130.0,
        permit_fee=70.0,
        profit_margin=0.24,
        equipment={"chainsaws": 40.0, "bucket": 230.0, "crane": 600.0, "chipper": 85.0, "rigging": 110.0}
    ),
    "ja-JP": RegionProfile(
        currency="JPY",
        labor_rate=14500.0,
        travel_fee=15000.0,
        fuel_cost=170.0,
        disposal_fee=25000.0,
        permit_fee=12000.0,
        profit_margin=0.25,
        equipment={"chainsaws": 7000.0, "bucket": 40000.0, "crane": 100000.0, "chipper": 15000.0, "rigging": 18000.0}
    ),
    "ko-KR": RegionProfile(
        currency="KRW",
        labor_rate=82000.0,
        travel_fee=120000.0,
        fuel_cost=1650.0,
        disposal_fee=200000.0,
        permit_fee=100000.0,
        profit_margin=0.23,
        equipment={"chainsaws": 60000.0, "bucket": 350000.0, "crane": 900000.0, "chipper": 130000.0, "rigging": 160000.0}
    ),
    "zh-CN": RegionProfile(
        currency="CNY",
        labor_rate=500.0,
        travel_fee=600.0,
        fuel_cost=8.0,
        disposal_fee=1000.0,
        permit_fee=500.0,
        profit_margin=0.20,
        equipment={"chainsaws": 300.0, "bucket": 1800.0, "crane": 4500.0, "chipper": 700.0, "rigging": 850.0}
    ),
    "ar-SA": RegionProfile(
        currency="SAR",
        labor_rate=390.0,
        travel_fee=300.0,
        fuel_cost=2.18,
        disposal_fee=500.0,
        permit_fee=280.0,
        profit_margin=0.26,
        equipment={"chainsaws": 170.0, "bucket": 950.0, "crane": 2500.0, "chipper": 350.0, "rigging": 450.0}
    ),
    "en-AU": RegionProfile(
        currency="AUD",
        labor_rate=150.0,
        travel_fee=125.0,
        fuel_cost=1.95,
        disposal_fee=210.0,
        permit_fee=110.0,
        profit_margin=0.22,
        equipment={"chainsaws": 70.0, "bucket": 380.0, "crane": 1000.0, "chipper": 140.0, "rigging": 180.0}
    ),
    "en-NZ": RegionProfile(
        currency="NZD",
        labor_rate=165.0,
        travel_fee=135.0,
        fuel_cost=2.65,
        disposal_fee=230.0,
        permit_fee=120.0,
        profit_margin=0.22,
        equipment={"chainsaws": 75.0, "bucket": 410.0, "crane": 1100.0, "chipper": 160.0, "rigging": 200.0}
    ),
    "en-GB": RegionProfile(
        currency="GBP",
        labor_rate=78.0,
        travel_fee=70.0,
        fuel_cost=1.45,
        disposal_fee=120.0,
        permit_fee=65.0,
        profit_margin=0.23,
        equipment={"chainsaws": 35.0, "bucket": 200.0, "crane": 520.0, "chipper": 75.0, "rigging": 95.0}
    )
}

class RegionalPricingEngine:
    @classmethod
    def get_profile(cls, locale: str) -> RegionProfile:
        return REGIONAL_PROFILES.get(locale, REGIONAL_PROFILES["en-US"])

class PricingEngine:
    @classmethod
    def calculate_quote(cls, job: JobAnalysis, locale: str = 'en-US') -> PricingResult:
        # 1. Fetch Profile
        profile = RegionalPricingEngine.get_profile(locale)
        display_currency = profile.currency
        
        # 2. Get Exchange Rate Snapshot
        rates_snapshot = exchange_rate_service.get_all_rates()
        exchange_rate = rates_snapshot.get(display_currency, 1.0)
        if exchange_rate <= 0:
            exchange_rate = 1.0
        
        exchange_rate_timestamp = 0.0
        if exchange_rate_service._last_updated:
            exchange_rate_timestamp = exchange_rate_service._last_updated.timestamp()
            
        def to_usd(val: float) -> float:
            return val / exchange_rate

        def to_local(usd_val: float) -> float:
            return usd_val * exchange_rate

        # 3. Pricing Logic strictly executed in Base Currency (USD)
        # Convert regional rates to USD
        labor_rate_usd = to_usd(profile.labor_rate)
        travel_fee_usd = to_usd(profile.travel_fee)
        fuel_cost_usd = to_usd(profile.fuel_cost)
        disposal_fee_usd = to_usd(profile.disposal_fee)
        permit_fee_usd = to_usd(profile.permit_fee)
        profit_margin = profile.profit_margin
        
        equip_usd = {k: to_usd(v) for k, v in profile.equipment.items()}
        
        # Premiums in USD
        emergency_premium_usd = to_usd(profile.emergency_premium) if job.work.emergency else 0.0
        storm_premium_usd = to_usd(profile.emergency_premium * 0.8) if job.work.emergency else 0.0 # derived storm premium
        crane_premium_usd = to_usd(profile.crane_premium) if job.equipment.crane else 0.0
        traffic_control_usd = to_usd(profile.traffic_control_cost) if job.site.traffic_control_required else 0.0
        road_closure_usd = to_usd(profile.road_closure_cost) if job.site.traffic_control_required else 0.0

        # Calculations
        crew_size = max(1, job.crew.recommended_size)
        hours = max(0.5, job.crew.estimated_hours)
        base_labor_usd = crew_size * hours * labor_rate_usd
        
        # Equipment USD
        equipment_cost_usd = equip_usd.get("chainsaws", 45.0)
        if job.equipment.bucket_truck:
            equipment_cost_usd += equip_usd.get("bucket", 250.0)
        if job.equipment.crane:
            equipment_cost_usd += equip_usd.get("crane", 650.0)
        if job.equipment.wood_chipper:
            equipment_cost_usd += equip_usd.get("chipper", 95.0)
        if job.equipment.rigging:
            equipment_cost_usd += equip_usd.get("rigging", 120.0)

        # Travel USD (Transit fee + Fuel loading based on distance)
        travel_cost_usd = travel_fee_usd + (fuel_cost_usd * 15.0) # default distance index 15

        # Waste Disposal USD
        disposal_cost_usd = disposal_fee_usd if job.work.cleanup else 0.0

        # Permit USD
        permit_fee_usd = permit_fee_usd if (job.site.traffic_control_required or job.site.powerline_distance_m < 3.0) else 0.0

        # Hazard Premium USD
        risk_score = max(0.0, min(10.0, job.risk.score))
        difficulty_multiplier = profile.risk_multipliers.get(job.risk.difficulty, 1.25)
        hazard_multiplier = (risk_score / 10.0) * 0.45 * difficulty_multiplier
        hazard_premium_usd = base_labor_usd * hazard_multiplier

        # Surcharges / Insurance USD
        subtotal_before_insurance_usd = (
            base_labor_usd + equipment_cost_usd + travel_cost_usd +
            hazard_premium_usd + disposal_cost_usd + permit_fee_usd +
            emergency_premium_usd + storm_premium_usd + crane_premium_usd +
            traffic_control_usd + road_closure_usd
        )
        insurance_usd = subtotal_before_insurance_usd * profile.insurance_loading

        # Final subtotal & target margin USD
        subtotal_usd = subtotal_before_insurance_usd + insurance_usd
        target_profit_usd = subtotal_usd * profit_margin
        total_estimated_usd = subtotal_usd + target_profit_usd

        # 4. Convert back to local currency for presentation
        base_labor_local = to_local(base_labor_usd)
        equipment_local = to_local(equipment_cost_usd)
        travel_local = to_local(travel_cost_usd)
        hazard_local = to_local(hazard_premium_usd)
        disposal_local = to_local(disposal_cost_usd)
        permit_local = to_local(permit_fee_usd)
        profit_local = to_local(target_profit_usd)
        insurance_local = to_local(insurance_usd)
        total_estimated_local = to_local(total_estimated_usd)

        # Build Explainability & Line Items
        explainability = [
            f"Base Labor: {crew_size} techs x {hours:.1f} hrs @ {profile.labor_rate} {display_currency}/hr",
            f"Hazard Surcharge: {risk_score:.1f}/10 ({hazard_multiplier*100:.1f}%)"
        ]

        line_items = [
            PricingLineItem(
                category="labor",
                description=f"Field Crew ({crew_size} Techs, {hours:.1f} hrs)",
                amount=round(base_labor_local, 2)
            ),
            PricingLineItem(
                category="equipment",
                description="Safety Gear & Heavy Machinery",
                amount=round(equipment_local, 2)
            ),
            PricingLineItem(
                category="travel",
                description="Fleet Transit & Logistics",
                amount=round(travel_local, 2)
            )
        ]

        if hazard_local > 0:
            line_items.append(PricingLineItem(
                category="hazard",
                description=f"Hazard Surcharge ({risk_score:.1f}/10)",
                amount=round(hazard_local, 2)
            ))
        if disposal_local > 0:
            line_items.append(PricingLineItem(
                category="disposal",
                description="Debris & Logs Disposal Fee",
                amount=round(disposal_local, 2)
            ))
        if permit_local > 0:
            line_items.append(PricingLineItem(
                category="permits",
                description="Municipal Permit Clearance",
                amount=round(permit_local, 2)
            ))
            
        if insurance_local > 0:
            line_items.append(PricingLineItem(
                category="insurance",
                description="Insurance & Liability Loading",
                amount=round(insurance_local, 2)
            ))

        line_items.append(PricingLineItem(
            category="margin",
            description=f"Target Profit & Risk Loading ({profit_margin*100:.0f}%)",
            amount=round(profit_local, 2)
        ))

        # 5. Snapshots & Breakdowns (Part 10)
        risk_breakdown = {
            "risk_score": risk_score,
            "difficulty": job.risk.difficulty,
            "hazard_multiplier": hazard_multiplier,
            "hazard_premium_usd": round(hazard_premium_usd, 2),
            "hazard_premium_display": round(hazard_local, 2)
        }
        feature_extraction = {
            "emergency": job.work.emergency,
            "stump_grinding": job.work.stump_grinding,
            "cleanup": job.work.cleanup,
            "crane": job.equipment.crane,
            "bucket_truck": job.equipment.bucket_truck,
            "rigging": job.equipment.rigging,
            "traffic_control": job.site.traffic_control_required,
            "powerline_distance": job.site.powerline_distance_m
        }
        labor_breakdown = {
            "crew_size": crew_size,
            "hours": hours,
            "hourly_rate_usd": round(labor_rate_usd, 2),
            "hourly_rate_display": profile.labor_rate,
            "total_labor_usd": round(base_labor_usd, 2),
            "total_labor_display": round(base_labor_local, 2)
        }
        equipment_breakdown = {
            "bucket_truck": job.equipment.bucket_truck,
            "crane": job.equipment.crane,
            "rigging": job.equipment.rigging,
            "wood_chipper": job.equipment.wood_chipper,
            "chainsaws": True,
            "total_equipment_usd": round(equipment_cost_usd, 2),
            "total_equipment_display": round(equipment_local, 2)
        }
        travel_breakdown = {
            "base_travel_usd": round(travel_fee_usd, 2),
            "base_travel_display": profile.travel_fee,
            "fuel_cost_usd": round(fuel_cost_usd, 2),
            "fuel_cost_display": profile.fuel_cost,
            "total_travel_usd": round(travel_cost_usd, 2),
            "total_travel_display": round(travel_local, 2)
        }
        insurance_breakdown = {
            "loading_ratio": profile.insurance_loading,
            "total_insurance_usd": round(insurance_usd, 2),
            "total_insurance_display": round(insurance_local, 2)
        }
        final_quote_breakdown = {
            "base_usd": round(total_estimated_usd, 2),
            "display_amount": round(total_estimated_local, 2),
            "display_currency": display_currency
        }

        return PricingResult(
            currency=display_currency,
            base_labor_cost=round(base_labor_local, 2),
            equipment_cost=round(equipment_local, 2),
            travel_cost=round(travel_local, 2),
            hazard_premium=round(hazard_local, 2),
            waste_disposal_cost=round(disposal_local, 2),
            permit_fee=round(permit_local, 2),
            target_profit=round(profit_local, 2),
            total_estimated=round(total_estimated_local, 2),
            line_items=line_items,
            explainability=explainability,
            
            # Snapshots
            display_currency=display_currency,
            exchange_rate_used=exchange_rate,
            exchange_rate_timestamp=exchange_rate_timestamp,
            currency_snapshot=rates_snapshot,
            region_profile_dump=profile.model_dump(),
            pricing_inputs=job.model_dump(),
            risk_breakdown=risk_breakdown,
            feature_extraction=feature_extraction,
            labor_breakdown=labor_breakdown,
            equipment_breakdown=equipment_breakdown,
            travel_breakdown=travel_breakdown,
            insurance_breakdown=insurance_breakdown,
            final_quote_breakdown=final_quote_breakdown
        )
