"""Google Ads and GA4 conversion helpers.

The public forms store a one-shot conversion in the session after the database
write succeeds. The next page render picks it up, emits the conversion event and
clears the flag, so refreshing the page (or submitting an invalid form) cannot
double-count a lead.
"""

from __future__ import annotations

import math
import re

from django.conf import settings

SESSION_KEY = "cf_ads_conversion"
KIND_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,39}$")


def _conversion_value(value) -> float:
    raw = value
    if raw is None:
        raw = getattr(settings, "GOOGLE_ADS_CONVERSION_VALUE", 0)
    try:
        number = float(raw)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(number):
        return 0.0
    return round(max(number, 0.0), 2)


def _conversion_currency(value) -> str:
    currency = str(value or "EUR").strip().upper()
    return currency if len(currency) == 3 and currency.isalpha() else "EUR"


def mark_conversion(request, kind: str, value=None) -> None:
    """Queue a conversion for the next rendered page."""
    if not KIND_PATTERN.match(str(kind)):
        raise ValueError(f"Invalid conversion kind: {kind!r}")
    request.session[SESSION_KEY] = {
        "kind": kind,
        "value": _conversion_value(value),
        "currency": _conversion_currency(
            getattr(settings, "GOOGLE_ADS_CONVERSION_CURRENCY", "EUR")
        ),
    }


def pop_conversion(request) -> dict | None:
    """Return and clear the pending conversion, if any."""
    data = request.session.pop(SESSION_KEY, None)
    if not isinstance(data, dict):
        return None

    kind = data.get("kind")
    if not isinstance(kind, str) or not KIND_PATTERN.match(kind):
        return None

    return {
        "kind": kind,
        "value": _conversion_value(data.get("value")),
        "currency": _conversion_currency(data.get("currency")),
    }
