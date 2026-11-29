from datetime import datetime
from app.core.regional import get_country_defaults
from app.core.pricing import format_currency_python, format_date_python

def test_country_defaults():
    usa = get_country_defaults("United States")
    assert usa["locale"] == "en-US"
    assert usa["default_currency"] == "USD"
    
    spain = get_country_defaults("Spain")
    assert spain["locale"] == "es-ES"
    assert spain["default_currency"] == "EUR"
    
    saudi = get_country_defaults("Saudi Arabia")
    assert saudi["locale"] == "ar-SA"
    assert saudi["default_currency"] == "SAR"

def test_currency_formatter():
    assert format_currency_python(1234.56, "en-US") == "$1,234.56"
    assert format_currency_python(1234.56, "es-ES") == "1.234,56 €"
    assert format_currency_python(1234.56, "fr-FR") == "1 234,56 €"
    assert format_currency_python(1234.56, "ja-JP") == "¥1,234"
    assert format_currency_python(1234.56, "zh-CN") == "¥1,234.56"
    assert format_currency_python(1234.56, "ar-SA") == "١,٢٣٤ ر.س"
    assert format_currency_python(1234.56, "ko-KR") == "₩1,234"
    assert format_currency_python(1234.56, "en-CA") == "$1,234.56"
    assert format_currency_python(1234.56, "en-AU") == "A$1,234.56"
    assert format_currency_python(1234.56, "en-NZ") == "NZ$1,234.56"
    assert format_currency_python(1234.56, "en-GB") == "£1,234.56"
    assert format_currency_python(1234.56, "it-IT") == "1.234,56 €"
    assert format_currency_python(1234.56, "nl-NL") == "1.234,56 €"
    
    # 3-argument signature verification
    assert format_currency_python(1234.56, "USD", "en-US") == "$1,234.56"
    assert format_currency_python(1234.56, "EUR", "es-ES") == "1.234,56 €"
    assert format_currency_python(1234.56, "KRW", "ko-KR") == "₩1,234"

def test_date_formatter():
    dt = datetime(2026, 6, 30)
    assert format_date_python(dt, "en-US") == "06/30/2026"
    assert format_date_python(dt, "es-ES") == "30/06/2026"
    assert format_date_python(dt, "de-DE") == "30.06.2026"
    assert format_date_python(dt, "ja-JP") == "2026/06/30"


def test_south_korea_regional_defaults():
    from app.core.regional import (
        COUNTRY_DEFAULTS, SUPPORTED_CURRENCIES, SUPPORTED_LANGUAGES, SUPPORTED_TIMEZONES, get_country_defaults,
    )

    assert "South Korea" in COUNTRY_DEFAULTS
    profile = get_country_defaults("South Korea")
    assert profile["country_code"] == "KR"
    assert profile["locale"] == "ko-KR"
    assert profile["default_language"] == "ko"
    assert profile["default_currency"] == "KRW"
    assert profile["timezone"] == "Asia/Seoul"
    # Everything the profile selects must pass the onboarding validation lists.
    assert profile["default_language"] in SUPPORTED_LANGUAGES
    assert profile["default_currency"] in SUPPORTED_CURRENCIES
    assert profile["timezone"] in SUPPORTED_TIMEZONES


def test_every_country_profile_passes_onboarding_validation():
    from app.core.regional import COUNTRY_DEFAULTS, SUPPORTED_CURRENCIES, SUPPORTED_LANGUAGES, SUPPORTED_TIMEZONES

    for name, profile in COUNTRY_DEFAULTS.items():
        assert profile["default_language"] in SUPPORTED_LANGUAGES, name
        assert profile["default_currency"] in SUPPORTED_CURRENCIES, name
        assert profile["timezone"] in SUPPORTED_TIMEZONES, name


def test_stripe_amounts_use_the_currency_minor_unit():
    from app.services.billing import to_stripe_amount

    # Zero-decimal currencies are sent as whole units.
    assert to_stripe_amount(207855.0, "KRW") == 207855
    assert to_stripe_amount(23170.0, "JPY") == 23170
    # Two-decimal currencies are sent in their smallest unit, including the ones
    # whose display price is rounded to whole units.
    assert to_stripe_amount(149.00, "USD") == 14900
    assert to_stripe_amount(137.08, "EUR") == 13708
    assert to_stripe_amount(1080.0, "CNY") == 108000
    assert to_stripe_amount(559.0, "SAR") == 55900
    assert to_stripe_amount(547.0, "aed") == 54700
