# app/deadlines/models.py
"""
Domain models for the Deadline Service — Pydantic V2 compatible.

Enforces:
- Comment required if Final-End ≠ Auto-End
- GAP > 1 day requires approval
"""

from datetime import date
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, field_validator, model_validator, ValidationInfo


class DeliverySource(str, Enum):
    ERV = "erv"
    EMAIL = "email"
    PDF = "pdf"
    OCR = "ocr"
    PHONE = "phone"


class Status(str, Enum):
    INGESTED = "ingested"
    PARSED = "parsed"
    CALCULATED = "calculated"
    VALIDATED = "validated"
    APPROVED = "approved"
    SYNCED = "synced"
    CLOSED = "closed"


class ProofDocument(BaseModel):
    filename: str
    hash_sha256: str
    ocr_quote: str
    timestamp: str  # ISO 8601


class Nachfrist(BaseModel):
    days: int
    reason: str


class Deadline(BaseModel):
    id: str
    title: str
    norm: str
    case_number: str
    client: str
    court: str
    delivery_source: DeliverySource
    start_date: date
    deadline_type: str
    duration: int
    duration_unit: str
    weekdays_only: bool
    rollover_rule: str
    auto_end_date: date
    final_end_date: date
    nachfristen: List[Nachfrist]
    comment: Optional[str] = None
    manual_override: bool = False
    status: Status
    print_status: str
    outlook_synced: bool
    outlook_event_id: Optional[str] = None  # ←←← NEW FIELD
    attorney_id: str
    associate_confirmed: bool
    last_modified: str
    proof_documents: List[ProofDocument]
    dms_versions: List[dict]
    timeline: List[str]

    @property
    def gap_days(self) -> int:
        return (self.final_end_date - self.auto_end_date).days

    @property
    def priority(self) -> str:
        days_remaining = (self.final_end_date - date.today()).days
        if days_remaining < 3:
            return "critical"
        elif days_remaining < 7:
            return "soon"
        else:
            return "ok"

    @field_validator("comment", mode="after")
    @classmethod
    def comment_required_if_final_end_differs_from_auto(cls, v, info: ValidationInfo):
        """
        V2 replacement for @validator(..., always=True).
        Runs after field assignment, with access to other fields via info.data.
        """
        auto_end = info.data.get("auto_end_date")
        final_end = info.data.get("final_end_date")
        if auto_end and final_end and auto_end != final_end:
            if not v or not v.strip():
                raise ValueError("Comment is required when Final-End differs from Auto-End")
        return v

    @model_validator(mode="after")
    def gap_policy_requires_approval(self):
        """
        V2 replacement for @root_validator.
        Operates on the fully constructed model instance (self).
        """
        gap = self.gap_days
        if abs(gap) > 1 and self.status not in (Status.APPROVED, Status.SYNCED, Status.CLOSED):
            raise ValueError("GAP > 1 day requires attorney approval")
        return self