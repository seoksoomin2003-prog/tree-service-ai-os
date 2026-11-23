import urllib.request
import json
import datetime
import logging

logger = logging.getLogger(__name__)

FALLBACK_RATES = {
    "USD": 1.0,
    "EUR": 0.92,
    "GBP": 0.79,
    "CAD": 1.36,
    "AUD": 1.51,
    "NZD": 1.64,
    "JPY": 155.5,
    "CNY": 7.26,
    "SAR": 3.75,
    "AED": 3.67,
    "KRW": 1395.0
}

class ExchangeRateService:
    def __init__(self):
        self._rates = dict(FALLBACK_RATES)
        self._last_updated = None
        self._cache_ttl_seconds = 86400  # 24 hours

    def get_rate(self, target_currency: str) -> float:
        target_currency = target_currency.upper()
        self._refresh_if_needed()
        return self._rates.get(target_currency, FALLBACK_RATES.get(target_currency, 1.0))

    def get_all_rates(self) -> dict:
        self._refresh_if_needed()
        return dict(self._rates)

    def _refresh_if_needed(self):
        now = datetime.datetime.now(datetime.timezone.utc)
        if self._last_updated and (now - self._last_updated).total_seconds() < self._cache_ttl_seconds:
            return

        try:
            req = urllib.request.Request(
                "https://api.frankfurter.app/latest?from=USD",
                headers={"User-Agent": "ArborAI-PricingEngine/1.0"}
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                api_rates = data.get("rates", {})
                self._rates["USD"] = 1.0
                for curr, rate in api_rates.items():
                    self._rates[curr] = float(rate)
                # Ensure fixed peg currencies if not present in Frankfurter API
                self._rates.setdefault("SAR", 3.75)
                self._rates.setdefault("AED", 3.67)
                self._last_updated = now
                logger.info("Successfully refreshed exchange rates from Frankfurter API")
        except Exception as e:
            logger.warning(f"Failed to fetch live exchange rates: {str(e)}. Using cached/fallback rates.")
            if not self._last_updated:
                self._rates = dict(FALLBACK_RATES)
                self._last_updated = now

exchange_rate_service = ExchangeRateService()
