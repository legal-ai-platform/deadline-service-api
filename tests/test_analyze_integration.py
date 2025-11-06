# tests/test_analyze_integration.py
import pytest
from httpx import AsyncClient
from app.main import app
from datetime import date
from freezegun import freeze_time

@pytest.mark.asyncio
@freeze_time("2025-10-01")  # Control "today" for relative deadlines
async def test_analyze_valid_deadline(mock_gemini_client):
    async with AsyncClient(app=app, base_url="http://test") as ac:
        payload = {
            "source_channel": "email",
            "contract_type": "rental_agreement",
            "text": "Die Zahlung ist fällig am 15.10.2025."
        }
        response = await ac.post("/analyze", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["deadlines"]) == 1
        dl = data["deadlines"][0]
        assert dl["date"] == "2025-10-15"
        assert dl["title"] == "Zahlungsfrist"
        assert dl["source_channel"] == "email"

@pytest.mark.asyncio
async def test_analyze_empty_text():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        payload = {
            "source_channel": "form",
            "contract_type": "purchase_contract",
            "text": "   "
        }
        response = await ac.post("/analyze", json=payload)
        assert response.status_code == 400
        assert response.json()["error_code"] == "MISSING_TEXT"

@pytest.mark.asyncio
async def test_analyze_no_deadlines_found(mock_gemini_client_empty):
    # mock_gemini_client_empty returns []
    async with AsyncClient(app=app, base_url="http://test") as ac:
        payload = {
            "source_channel": "upload",
            "contract_type": "employment_contract",
            "text": "Bitte antworten Sie baldmöglichst."
        }
        response = await ac.post("/analyze", json=payload)
        assert response.status_code == 204

@pytest.mark.asyncio
async def test_analyze_gemini_error(mock_gemini_client_error):
    async with AsyncClient(app=app, base_url="http://test") as ac:
        payload = {
            "source_channel": "email",
            "contract_type": "rental_agreement",
            "text": "Test"
        }
        response = await ac.post("/analyze", json=payload)
        assert response.status_code == 500
        assert "AI_PROCESSING_ERROR" in response.json()["error_code"]