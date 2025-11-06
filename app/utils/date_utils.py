# app/utils/date_utils.py
from datetime import date, timedelta
from typing import Set
import json
import os
from pathlib import Path
import requests

CACHE_DIR = Path("var/cache")
HOLIDAY_CACHE_FILE = CACHE_DIR / "austrian_holidays.json"

def _fetch_holidays_for_year(year: int) -> Set[date]:
    url = f"https://date.nager.at/api/v3/PublicHolidays/{year}/AT"
    response = requests.get(url)
    response.raise_for_status()
    data = response.json()
    # Only include nationwide public holidays (marked "global": true)
    return {date.fromisoformat(h["date"]) for h in data if h.get("global", False)}

def _load_cached_holidays() -> dict:
    if HOLIDAY_CACHE_FILE.exists():
        with open(HOLIDAY_CACHE_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
            return {int(y): {date.fromisoformat(d) for d in days} for y, days in raw.items()}
    return {}

def _save_cached_holidays(holidays_by_year: dict):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    serializable = {
        str(year): sorted(d.isoformat() for d in dates)
        for year, dates in holidays_by_year.items()
    }
    with open(HOLIDAY_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(serializable, f, indent=2)

def get_austrian_holidays_in_range(start_year: int, end_year: int) -> Set[date]:
    cached = _load_cached_holidays()
    all_holidays: Set[date] = set()
    updated = False

    for year in range(start_year, end_year + 1):
        if year not in cached:
            try:
                cached[year] = _fetch_holidays_for_year(year)
                updated = True
            except requests.HTTPError as e:
                # Optional: log warning if year not available (e.g., too far in future)
                print(f"Warning: Could not fetch holidays for {year}: {e}")
                continue
        all_holidays.update(cached[year])

    if updated:
        _save_cached_holidays(cached)

    return all_holidays

# Preload holidays for a reasonable window (e.g., 2024–2027)
AUSTRIAN_HOLIDAYS: Set[date] = get_austrian_holidays_in_range(2024, 2027)

# Business day logic
def is_business_day(d: date) -> bool:
    if d.weekday() >= 5:  # Sat=5, Sun=6
        return False
    return d not in AUSTRIAN_HOLIDAYS

def next_business_day(d: date) -> date:
    candidate = d
    while not is_business_day(candidate):
        candidate += timedelta(days=1)
    return candidate

def adjust_to_business_day(d: date) -> date:
    return next_business_day(d)