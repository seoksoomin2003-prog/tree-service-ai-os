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
