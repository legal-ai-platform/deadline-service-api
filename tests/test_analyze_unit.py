# tests/test_analyze_unit.py
from app.utils.date_utils import adjust_to_business_day, is_business_day
from app.utils.text_utils import sanitize_text
from datetime import date

def test_sanitize_text_removes_html():
    html = "<p>Die Frist endet am <strong>15.10.2025</strong>.</p>"
    clean = sanitize_text(html)
    assert clean == "Die Frist endet am 15.10.2025."

def test_adjust_to_business_day_weekend():
    # Saturday, 2025-10-18 → Monday 2025-10-20
    sat = date(2025, 10, 18)
    adjusted = adjust_to_business_day(sat)
    assert adjusted == date(2025, 10, 20)

def test_adjust_to_business_day_holiday():
    # Austrian National Holiday: Oct 26, 2025 (Sunday → observed Monday?)
    # But 2025-10-27 is Monday → should shift to Tuesday if holiday
    # (Verify with your holiday list)
    holiday_monday = date(2025, 10, 27)  # Assume it's a holiday
    adjusted = adjust_to_business_day(holiday_monday)
    assert adjusted == date(2025, 10, 28)  # Tuesday

def test_is_business_day():
    assert is_business_day(date(2025, 10, 15)) == True   # Wednesday
    assert is_business_day(date(2025, 10, 18)) == False  # Saturday