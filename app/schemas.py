# app/schemas.py
from typing import Literal, Optional, Union
from pydantic import BaseModel, Field
from datetime import date

# --- Shared Output Models (unchanged) ---
class ExtractedDeadline(BaseModel):
    date: str  # ISO format YYYY-MM-DD
    title: str
    description: Optional[str] = None
    confidence: float
    source_span_start: Optional[int] = None
    source_span_end: Optional[int] = None
    legal_basis: Optional[str] = None

class DeadlineOutput(ExtractedDeadline):
    source_channel: str
    case_id: Optional[str] = None
    document_id: Optional[str] = None

class AnalysisResponse(BaseModel):
    deadlines: list[DeadlineOutput]

# --- Input Variants ---
class EmailInput(BaseModel):
    source_type: Literal["email"]
    subject: str
    body: str
    received_at: str  # ISO 8601 datetime
    message_id: str
    sender: str
    case_id: Optional[str] = None
    document_id: Optional[str] = None
    locale: str = "de-AT"
    contract_type: str = "unknown"

class CourtPortalInput(BaseModel):
    source_type: Literal["court_portal"]
    case_id: str
    document_title: str
    full_text: str
    issued_at: str  # ISO date or datetime
    portal_id: str
    document_id: Optional[str] = None
    locale: str = "de-AT"
    contract_type: str = "unknown"

class FormInput(BaseModel):
    source_type: Literal["form"]
    form_type: str  # e.g., "appeal", "complaint"
    user_input: str
    submitted_at: str
    case_id: Optional[str] = None
    document_id: Optional[str] = None
    locale: str = "de-AT"
    contract_type: str = "unknown"

# Discriminated union
AnalyzeInput = Union[EmailInput, CourtPortalInput, FormInput]

# Keep old model for backward compatibility (optional)
class DeadlineAnalysisRequest(BaseModel):
    text: str
    source_channel: str
    contract_type: str = "unknown"
    case_id: Optional[str] = None
    document_id: Optional[str] = None
    locale: str = "de-AT"