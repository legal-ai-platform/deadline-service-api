# app/ai/llama_client.py
import json
from typing import List
from app.schemas import ExtractedDeadline
from app.config import settings
import asyncio
from groq import AsyncGroq

# Initialize Groq async client
client = AsyncGroq(api_key=settings.groq_api_key)

MODEL_NAME = "llama-3.3-70b-versatile"

# System prompt: request a JSON OBJECT (not array) to comply with Groq's JSON mode
SYSTEM_PROMPT = """
Du bist ein präziser juristischer Assistent mit Spezialisierung auf österreichisches Recht.
Extrahiere alle relevanten Fristen und Termine aus dem Text.

Gib **ausschließlich** ein **einziges JSON-Objekt** im folgenden Format zurück – **kein Markdown, kein Text davor oder danach**:

{{
  "deadlines": [
    {{
      "date": "YYYY-MM-DD",
      "title": "Kurze Bezeichnung",
      "description": "Optionale Erläuterung",
      "confidence": 0.95,
      "source_span_start": 123,
      "source_span_end": 150,
      "legal_basis": "z.B. § 12 ABGB"
    }}
  ]
}}

Regeln:
- Nur klare, rechtlich bindende Fristen mit konkreten Zeitangaben.
- Verwende ISO-8601 (YYYY-MM-DD).
- Für relative Fristen: Bezug auf genanntes Datum oder heute ({current_date}).
- Wende österreichische Feiertagsregeln an: Fällt der letzte Tag auf Wochenende/Feiertag, verlängere auf nächsten Werktag.
- Confidence-Werte:
    - 0.9–1.0: Klare absolute Frist
    - 0.7–0.89: Relative Frist mit Bezugsdatum
    - ≤0.6: Weglassen (nicht ausgeben)
- Ignoriere vage Formulierungen wie „baldmöglichst“, „zeitnah“, „nach Eingang“.
- Wenn keine Fristen gefunden werden: Gib `"deadlines": []` zurück.
- Keine Erklärungen, kein Markdown, keine Codeblöcke.
"""

USER_PROMPT_TEMPLATE = """
Vertragstyp: {contract_type}

Text zur Analyse:
{text}
"""


async def extract_deadlines_with_llama(
    text: str,
    contract_type: str,
    current_date: str
) -> List[ExtractedDeadline]:
    """
    Extracts deadlines from legal text using LLaMA 3.3 70B via Groq.
    Returns a list of validated ExtractedDeadline objects.
    """
    system_prompt = SYSTEM_PROMPT.format(current_date=current_date)
    user_prompt = USER_PROMPT_TEMPLATE.format(
        contract_type=contract_type,
        text=text
    )

    try:
        # Call Groq with JSON mode enabled
        response = await asyncio.wait_for(
            client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.0,          # Deterministic output
                max_tokens=2000,
                response_format={"type": "json_object"}  # ✅ Enforces valid JSON
            ),
            timeout=30.0
        )

        raw_content = response.choices[0].message.content.strip()

        # Parse the guaranteed-valid JSON
        try:
            parsed = json.loads(raw_content)
            deadlines_list = parsed.get("deadlines", [])
            if not isinstance(deadlines_list, list):
                raise ValueError("Field 'deadlines' must be a JSON array")
        except json.JSONDecodeError as e:
            # This should never happen with response_format=json_object, but guard anyway
            raise RuntimeError(f"Groq returned invalid JSON despite JSON mode: {e}. Raw: {raw_content[:300]}")

        # Validate and convert to Pydantic models
        return [ExtractedDeadline(**item) for item in deadlines_list]

    except asyncio.TimeoutError:
        raise RuntimeError("Groq API request timed out after 30 seconds")
    except Exception as e:
        raise RuntimeError(f"LLaMA processing failed: {str(e)}")