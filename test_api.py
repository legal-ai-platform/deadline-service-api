# test_api.py
import asyncio
from app.ai.gemini_client import extract_deadlines_with_gemini

async def test_gemini():
    result = await extract_deadlines_with_gemini(
        text="Die Zahlung ist fällig am 15.10.2025.",
        contract_type="purchase_contract",
        current_date="2025-06-15"
    )
    print("✅ Extracted deadlines:", result)

if __name__ == "__main__":
    asyncio.run(test_gemini())