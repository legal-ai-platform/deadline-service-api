# tests/deadlines/test_models.py
"""
Unit tests for the Deadline domain model.

Focus: business rule enforcement at the data layer.
"""

import pytest
from datetime import date, timedelta
from models import Deadline, DeliverySource, Status, Nachfrist


def test_valid_deadline_creation():
    """Test that a fully compliant deadline model can be created."""
    now = date.today()
    deadline = Deadline(
        id="dl-001",
        title="Appeal Deadline",
        norm="ZPO §464",
        case_number="ABC-2025-001",
        client="Max Mustermann",
        court="LG Wien",
        delivery_source=DeliverySource.PDF,
        start_date=now,
        deadline_type="statutory",
        duration=14,
        duration_unit="days",
        weekdays_only=True,
        rollover_rule="next_workday",
        auto_end_date=now + timedelta(days=14),
        final_end_date=now + timedelta(days=14),  # matches AI
        nachfristen=[],
        comment=None,
        manual_override=False,
        status=Status.CALCULATED,
        print_status="pass",
        outlook_synced=False,
        attorney_id="attorney-123",
        associate_confirmed=False,
        last_modified="2025-10-20T10:00:00Z",
        proof_documents=[],
        dms_versions=[],
        timeline=["ingested", "parsed", "calculated"]
    )
    assert deadline.gap_days == 0
    assert deadline.priority in ("critical", "soon", "ok")


def test_comment_required_when_final_end_differs():
    """Test that omitting comment when changing final_end raises error."""
    now = date.today()
    with pytest.raises(ValueError, match="Comment is required"):
        Deadline(
            id="dl-002",
            title="Test",
            norm="ZPO §500",
            case_number="XYZ-001",
            client="Client A",
            court="OGH",
            delivery_source=DeliverySource.OCR,
            start_date=now,
            deadline_type="relative",
            duration=10,
            duration_unit="days",
            weekdays_only=False,
            rollover_rule="skip",
            auto_end_date=now + timedelta(days=10),
            final_end_date=now + timedelta(days=12),  # changed!
            nachfristen=[],
            comment="",  # ← empty → invalid
            manual_override=True,
            status=Status.VALIDATED,
            print_status="pass",
            outlook_synced=False,
            attorney_id="attorney-123",
            associate_confirmed=True,
            last_modified="2025-10-20T10:00:00Z",
            proof_documents=[],
            dms_versions=[],
            timeline=["ingested", "validated"]
        )


def test_gap_policy_blocks_large_unapproved_deviation():
    """GAP > 1 day must have approved status."""
    now = date.today()
    with pytest.raises(ValueError, match="GAP > 1 day requires attorney approval"):
        Deadline(
            id="dl-003",
            title="Large Deviation",
            norm="EO §30",
            case_number="DEV-001",
            client="Test Client",
            court="BGH",
            delivery_source=DeliverySource.EMAIL,
            start_date=now,
            deadline_type="statutory",
            duration=7,
            duration_unit="days",
            weekdays_only=True,
            rollover_rule="next_workday",
            auto_end_date=now + timedelta(days=7),
            final_end_date=now + timedelta(days=10),  # GAP = +3
            nachfristen=[],
            comment="Extended due to holiday",
            manual_override=True,
            status=Status.VALIDATED,  # ← not approved → invalid
            print_status="fail",
            outlook_synced=False,
            attorney_id="attorney-123",
            associate_confirmed=True,
            last_modified="2025-10-20T10:00:00Z",
            proof_documents=[],
            dms_versions=[],
            timeline=["calculated", "validated"]
        )


def test_priority_computation():
    """Test priority levels based on days remaining."""
    base = date.today()

    # Critical: <3 days
    d1 = Deadline(
        id="d1", final_end_date=base + timedelta(days=2), auto_end_date=base + timedelta(days=2),
        **_minimal_deadline_fields()
    )
    assert d1.priority == "critical"

    # Soon: <7 days
    d2 = Deadline(
        id="d2", final_end_date=base + timedelta(days=5), auto_end_date=base + timedelta(days=5),
        **_minimal_deadline_fields()
    )
    assert d2.priority == "soon"

    # OK: ≥7 days
    d3 = Deadline(
        id="d3", final_end_date=base + timedelta(days=10), auto_end_date=base + timedelta(days=10),
        **_minimal_deadline_fields()
    )
    assert d3.priority == "ok"


# --- Helper ---
def _minimal_deadline_fields():
    """Return minimal required fields to construct a Deadline (for testing)."""
    return {
        "title": "Test",
        "norm": "Test §1",
        "case_number": "TEST-001",
        "client": "Test Client",
        "court": "Test Court",
        "delivery_source": DeliverySource.PDF,
        "start_date": date.today(),
        "deadline_type": "test",
        "duration": 1,
        "duration_unit": "days",
        "weekdays_only": False,
        "rollover_rule": "skip",
        "nachfristen": [],
        "manual_override": False,
        "status": Status.INGESTED,
        "print_status": "pass",
        "outlook_synced": False,
        "attorney_id": "test-attorney",
        "associate_confirmed": False,
        "last_modified": "2025-10-20T00:00:00Z",
        "proof_documents": [],
        "dms_versions": [],
        "timeline": ["ingested"]
    }