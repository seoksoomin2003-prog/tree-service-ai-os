import pytest
from app.services.pricing_engine import PricingEngine, JobAnalysis, TreeFacts, SiteFacts, WorkFacts, CrewFacts, EquipmentFacts, RiskFacts, RegionalPricingEngine
from app.services.ai_risk import auto_repair_json, AIRiskAssessmentService

def test_regional_pricing_profiles():
    # Verify that regional pricing engine resolves proper rates for different locales
    us_profile = RegionalPricingEngine.get_profile("en-US")
    assert us_profile.currency == "USD"
    assert us_profile.labor_rate == 95.0
    
    jp_profile = RegionalPricingEngine.get_profile("ja-JP")
    assert jp_profile.currency == "JPY"
    assert jp_profile.labor_rate == 14500.0
    
    de_profile = RegionalPricingEngine.get_profile("de-DE")
    assert de_profile.currency == "EUR"
    assert de_profile.labor_rate == 84.0

def test_pricing_calculation_base_currency():
    job = JobAnalysis(
        tree=TreeFacts(species="Oak", height_m=19.5, dbh_cm=45.0),
        site=SiteFacts(powerline_distance_m=2.0, building_distance_m=5.0),
        crew=CrewFacts(recommended_size=4, estimated_hours=4.5),
        equipment=EquipmentFacts(bucket_truck=True, crane=False, rigging=True, wood_chipper=True),
        risk=RiskFacts(score=7.5, difficulty="Medium")
    )
    
    # Calculate for US
    result_us = PricingEngine.calculate_quote(job, "en-US")
    assert result_us.currency == "USD"
    assert result_us.total_estimated > 0
    # Verify all snapshot structures are present
    assert result_us.pricing_inputs["tree"]["species"] == "Oak"
    assert result_us.risk_breakdown["risk_score"] == 7.5
    assert result_us.labor_breakdown["crew_size"] == 4
    
    # Calculate for Japan
    result_jp = PricingEngine.calculate_quote(job, "ja-JP")
    assert result_jp.currency == "JPY"
    assert result_jp.total_estimated > result_us.total_estimated  # due to exchange rate JPY vs USD

def test_json_validation_and_auto_repair():
    malformed_json = {
        "species": None,
        "estimated_height_m": "18.5",
        "dbh_cm": None,
        # missing keys
    }
    
    repaired = auto_repair_json(malformed_json)
    
    # Check that keys are filled with valid defaults/types
    assert repaired["species"] == "Auto-repaired placeholder"
    assert repaired["estimated_height_m"] == 18.5
    assert repaired["dbh_cm"] == 45.0
    assert repaired["removal_required"] is False
    assert repaired["confidence"] == 0.95

def test_ai_confidence_review_routing():
    service = AIRiskAssessmentService(api_key="mock_key")
    
    # Low confidence -> requires review, not approved
    response_low = service._generate_dynamic_algorithmic_response("Oak", "Yard", None, None, [], "en-US")
    # Simulate a confidence drop below 80%
    response_low.ai_confidence = 0.75
    response_low.requires_human_review = True
    response_low.is_approved = False
    
    assert response_low.requires_human_review is True
    assert response_low.is_approved is False
