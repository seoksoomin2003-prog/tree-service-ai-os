import jwt
from datetime import datetime
from typing import Optional
from uuid import UUID
from fastapi import Request
from app.core.config import settings
from app.core.security import ALGORITHM
from app.db.session import SessionLocal
from app.models.domain import Tenant
from app.services.exchange_rate import exchange_rate_service

BASE_USD_PRICES = {
    "starter": {
        "name": "Starter Fleet",
        "base_usd": 149.00
    },
    "scale": {
        "name": "Scale Engine",
        "base_usd": 349.00
    }
}

# Keep PRICING_CONFIG for backward compatibility references
PRICING_CONFIG = BASE_USD_PRICES

CURRENCY_SYMBOLS = {
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "CAD": "$",
    "AUD": "A$",
    "NZD": "NZ$",
    "JPY": "¥",
    "KRW": "₩",
    "CNY": "¥",
    "SAR": "ر.س",
    "AED": "د.إ"
}

def resolve_currency_from_locale(locale: str) -> str:
    locale_map = {
        "en-US": "USD",
        "en-CA": "CAD",
        "en-AU": "AUD",
        "en-NZ": "NZD",
        "en-GB": "GBP",
        "es-ES": "EUR",
        "fr-FR": "EUR",
        "de-DE": "EUR",
        "it-IT": "EUR",
        "nl-NL": "EUR",
        "ja-JP": "JPY",
        "ko-KR": "KRW",
        "zh-CN": "CNY",
        "ar-SA": "SAR",
        "ar-AE": "AED"
    }
    lang = locale.split("-")[0]
    lang_map = {
        "en": "USD",
        "es": "EUR",
        "fr": "EUR",
        "de": "EUR",
        "it": "EUR",
        "nl": "EUR",
        "ja": "JPY",
        "ko": "KRW",
        "zh": "CNY",
        "ar": "AED"
    }
    return locale_map.get(locale, lang_map.get(lang, "USD"))

def get_converted_price(base_usd_amount: float, target_currency: str) -> float:
    rate = exchange_rate_service.get_rate(target_currency)
    converted = base_usd_amount * rate
    # Zero-decimal currencies
    if target_currency.upper() in ["JPY", "KRW", "CNY", "SAR", "AED"]:
        return float(round(converted))
    return float(round(converted, 2))

def format_currency_python(amount: float, locale_or_currency: str, locale: Optional[str] = None) -> str:
    if locale is None:
        locale = locale_or_currency
        currency = resolve_currency_from_locale(locale)
    else:
        currency = locale_or_currency

    is_zero_decimal = currency.upper() in ["JPY", "KRW", "SAR", "AED"]
    symbol = CURRENCY_SYMBOLS.get(currency.upper(), "$")
    
    is_euro_style = any(lang in locale.lower() for lang in ["de", "es", "fr", "it", "nl"])
    is_french = "fr" in locale.lower()
    
    if is_euro_style:
        if not is_zero_decimal:
            parts = f"{amount:.2f}".split(".")
            if is_french:
                integer_part = f"{int(parts[0]):,}".replace(",", " ")
            else:
                integer_part = f"{int(parts[0]):,}".replace(",", ".")
            formatted_val = f"{integer_part},{parts[1]}"
        else:
            if is_french:
                formatted_val = f"{int(amount):,}".replace(",", " ")
            else:
                formatted_val = f"{int(amount):,}".replace(",", ".")
        return f"{formatted_val} {symbol}"

    arabic_numerals = {"0": "٠", "1": "١", "2": "٢", "3": "٣", "4": "٤", "5": "٥", "6": "٦", "7": "٧", "8": "٨", "9": "٩"}
    
    if "ar" in locale.lower():
        if is_zero_decimal:
            val_str = f"{int(amount):,}"
        else:
            val_str = f"{amount:,.2f}"
        translated = "".join(arabic_numerals.get(char, char) for char in val_str)
        return f"{translated} {symbol}"

    if is_zero_decimal:
        formatted_val = f"{int(amount):,}"
    else:
        formatted_val = f"{amount:,.2f}"
        
    return f"{symbol}{formatted_val}"

def format_date_python(dt: datetime, locale_code: str) -> str:
    if locale_code == "en-US":
        return dt.strftime("%m/%d/%Y")
    elif locale_code in ["es-ES", "fr-FR", "ar-SA", "en-AU", "en-NZ", "en-GB", "it-IT"]:
        return dt.strftime("%d/%m/%Y")
    elif locale_code == "de-DE":
        return dt.strftime("%d.%m.%Y")
    elif locale_code == "nl-NL":
        return dt.strftime("%d-%m-%Y")
    elif locale_code in ["ja-JP", "zh-CN", "ko-KR"]:
        return dt.strftime("%Y/%m/%d")
    elif locale_code == "en-CA":
        return dt.strftime("%Y-%m-%d")
    return dt.strftime("%m/%d/%Y")

def get_localized_period(locale: str) -> str:
    period_map = {
        "en": "/month",
        "es": "/mes",
        "fr": "/mois",
        "de": "/Monat",
        "ja": "/月",
        "zh": "/月",
        "ar": "/شهريًا",
        "it": "/mese",
        "nl": "/maand",
        "ko": "/월"
    }
    lang = locale.split("-")[0]
    return period_map.get(lang, "/month")
