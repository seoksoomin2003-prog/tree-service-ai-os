COUNTRY_DEFAULTS = {
    "United States": {
        "country": "United States",
        "default_language": "en",
        "default_currency": "USD",
        "timezone": "America/New_York",
        "date_format": "MM/DD/YYYY",
        "number_format": "en-US",
    },
    "Canada": {
        "country": "Canada",
        "default_language": "en",
        "default_currency": "CAD",
        "timezone": "America/Chicago",
        "date_format": "MM/DD/YYYY",
        "number_format": "en-CA",
    },
    "Australia": {
        "country": "Australia",
        "default_language": "en",
        "default_currency": "AUD",
        "timezone": "Australia/Sydney",
        "date_format": "DD/MM/YYYY",
        "number_format": "en-AU",
    },
    "United Kingdom": {
        "country": "United Kingdom",
        "default_language": "en",
        "default_currency": "GBP",
        "timezone": "Europe/London",
        "date_format": "DD/MM/YYYY",
        "number_format": "en-GB",
    },
}

SUPPORTED_LANGUAGES = {"en", "ko", "ja", "zh", "es", "fr", "de"}
SUPPORTED_CURRENCIES = {"USD", "CAD", "AUD", "GBP"}
SUPPORTED_TIMEZONES = {
    "America/New_York",
    "America/Chicago",
    "America/Los_Angeles",
    "Australia/Sydney",
    "Europe/London",
}


def get_country_defaults(country: str) -> dict:
    return COUNTRY_DEFAULTS[country]
