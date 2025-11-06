# tests/test_gemini_client.py
from app.ai.gemini_client import PROMPT_TEMPLATE

def test_prompt_includes_current_date():
    prompt = PROMPT_TEMPLATE.format(
        current_date="2025-10-01",
        contract_type="rental_agreement",
        text="Test text"
    )
    assert "2025-10-01" in prompt
    assert "rental_agreement" in prompt
    assert "Test text" in prompt

# If not using response_schema, test JSON parsing resilience
def test_gemini_response_parsing():
    # Simulate malformed but recoverable JSON
    pass