# tests/test_date_utils.py
import pytest
from datetime import date
from date_utils import adjust_to_business_day, is_business_day

def test_weekday_is_business_day():
    assert is_business_day(date(2024, 10, 15)) == True  # Wednesday

def test_saturday_is_not_business():
    assert is_business_day(date(2024, 10, 19)) == False  # Saturday

def test_sunday_is_not_business():
    assert is_business_day(date(2024, 10, 20)) == False  # Sunday

def test_austrian_holiday_is_not_business():
    assert is_business_day(date(2024, 10, 26)) == False  # Nationalfeiertag

def test_adjust_weekend_to_monday():
    # Saturday → Monday
    result = adjust_to_business_day(date(2024, 10, 19))
    assert result == date(2024, 10, 21)

def test_adjust_sunday_to_monday():
    result = adjust_to_business_day(date(2024, 10, 20))
    assert result == date(2024, 10, 21)

def test_adjust_holiday_to_next_workday():
    # Nationalfeiertag = Sat, Oct 26, 2024 → next workday = Mon, Oct 28
    result = adjust_to_business_day(date(2024, 10, 26))
    assert result == date(2024, 10, 28)

def test_valid_business_day_unchanged():
    d = date(2024, 10, 15)  # Wednesday, not holiday
    assert adjust_to_business_day(d) == d