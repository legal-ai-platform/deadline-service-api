# tests/conftest.py
import pytest
from unittest.mock import AsyncMock, patch
from datetime import date
from app.schemas import GeminiDeadline

# Sample mock responses
MOCK_DEADLINES = [
    GeminiDeadline(
        date=date(2025, 10, 15),
        title="Zahlungsfrist",
        description="Die Zahlung ist fällig am 15.10.2025.",
        confidence=0.95
    )
]

@pytest.fixture
def mock_gemini_client():
    with patch("app.routers.analyze.extract_deadlines_with_gemini", new_callable=AsyncMock) as mock:
        mock.return_value = MOCK_DEADLINES
        yield mock