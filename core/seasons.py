"""Date-driven seasonal styling for the public site.

Two lightweight themes are available: Christmas (1 December to 6 January) and
Easter (Palm Sunday through Easter Monday). Nothing is stored in the database;
the active season is inferred from the current date on every request, so the
theme switches on its own.

Set ``DJANGO_SEASONAL_THEME`` to ``christmas`` or ``easter`` to preview a theme
outside its window, or to ``off`` to disable seasonal styling entirely.
"""

from __future__ import annotations

from datetime import date, timedelta

from django.conf import settings
from django.utils import timezone

CHRISTMAS = "christmas"
EASTER = "easter"
AUTO = "auto"
OFF_VALUES = {"off", "none", "false", "0"}
VALID_SEASONS = {CHRISTMAS, EASTER}

# Pre-made seasonal brand artwork lives in static/images/brand. The navbar and
# footer use the matching logo and icon for the active season.
DEFAULT_BRAND_ASSETS = {
    "logo": "images/brand/logo-alt.webp",
    "icon": "images/brand/icon.webp",
}
SEASON_BRAND_ASSETS = {
    CHRISTMAS: {
        "logo": "images/brand/logo-santa-hat-alt.webp",
        "icon": "images/brand/icon-santa-hat.webp",
    },
    EASTER: {
        "logo": "images/brand/logo-easter-eggs-alt.webp",
        "icon": "images/brand/icon-easter-eggs.webp",
    },
}


def easter_sunday(year: int) -> date:
    """Return Easter Sunday for ``year`` (Gregorian calendar).

    This is the anonymous Gregorian algorithm, which is valid for all years
    from 1583 onwards.
    """
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    month = (h + ell - 7 * m + 114) // 31
    day = ((h + ell - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def christmas_window(year: int) -> tuple[date, date]:
    """Return the inclusive Christmas window for the given year."""
    return date(year, 12, 1), date(year + 1, 1, 6)


def easter_window(year: int) -> tuple[date, date]:
    """Return the inclusive Easter window: Palm Sunday to Easter Monday."""
    sunday = easter_sunday(year)
    return sunday - timedelta(days=7), sunday + timedelta(days=1)


def season_for_date(day: date) -> str:
    """Return the active season slug for ``day``, or an empty string."""
    for year in (day.year - 1, day.year):
        start, end = christmas_window(year)
        if start <= day <= end:
            return CHRISTMAS

    start, end = easter_window(day.year)
    if start <= day <= end:
        return EASTER

    return ""


def current_season(today: date | None = None) -> str:
    """Return the season slug to render, honouring the preview/disable setting."""
    override = str(getattr(settings, "SEASONAL_THEME", AUTO) or AUTO).strip().lower()

    if override in OFF_VALUES:
        return ""
    if override in VALID_SEASONS:
        return override

    return season_for_date(today or timezone.localdate())


def seasonal_theme(request) -> dict:
    """Expose the active season and brand artwork to every template."""
    season = current_season()
    assets = SEASON_BRAND_ASSETS.get(season, DEFAULT_BRAND_ASSETS)
    return {
        "SEASON": season,
        "SEASON_LOGO": assets["logo"],
        "SEASON_ICON": assets["icon"],
    }
