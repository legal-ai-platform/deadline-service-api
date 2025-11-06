# tests/deadlines/test_service.py
"""
Unit tests for DeadlineService.

Covers:
- Business rule enforcement
- Status transitions
- Dashboard filtering
- Error cases
"""

import pytest
from datetime import date, timedelta
from models import Deadline, Status, DeliverySource, ProofDocument
from repository import InMemoryDeadlineRepository
from service import (
    DeadlineService,
    ValidationError,
    UnauthorizedActionError,
)
import pytest_asyncio

@pytest_asyncio.fixture
async def service(sample_deadline):
    repo = InMemoryDeadlineRepository()
    await repo.create(sample_deadline)
    return DeadlineService(repository=repo)




@pytest.fixture
def sample_deadline() -> Deadline:
    """Create a valid base deadline for testing."""
    today = date.today()
    return Deadline(
        id="dl-001",
        title="Appeal Deadline",
        norm="ZPO §464",
        case_number="AZ 123/2025",
        client="Mustermandant GmbH",
        court="OGH",
        delivery_source=DeliverySource.PDF,
        start_date=today,
        deadline_type="statutory",
        duration=14,
        duration_unit="days",
        weekdays_only=True,
        rollover_rule="next_workday",
        auto_end_date=today + timedelta(days=14),
        final_end_date=today + timedelta(days=14),  # matches auto
        nachfristen=[],
        comment=None,
        manual_override=False,
        status=Status.CALCULATED,
        print_status="pass",
        outlook_synced=False,
        attorney_id="attorney-123",
        associate_confirmed=False,
        last_modified="2025-10-20T10:00:00Z",
        proof_documents=[
            ProofDocument(
                filename="notice.pdf",
                hash_sha256="a1b2c3...",
                ocr_quote="Die Frist endet am 14. Tag.",
                timestamp="2025-10-20T09:00:00Z"
            )
        ],
        dms_versions=[],
        timeline=["ingested", "parsed", "calculated"]
    )




# === TESTS: Business Rule Enforcement ===

@pytest.mark.asyncio
async def test_update_requires_comment_when_final_end_changes(service, sample_deadline):
    # Change final_end_date away from auto_end_date without comment
    update_data = {"final_end_date": sample_deadline.auto_end_date + timedelta(days=2)}

    with pytest.raises(ValidationError) as exc_info:
        await service.update_deadline(
            deadline_id="dl-001",
            update_data = update_data,
            current_user_id="associate-456",
            is_attorney=False
        )
    assert "Comment is required" in str(exc_info.value.message)


@pytest.mark.asyncio
async def test_update_allows_final_end_change_with_comment(service, sample_deadline):
    update_data = {
        "final_end_date": sample_deadline.auto_end_date + timedelta(days=2),
        "comment": "Court holiday on auto-end date."
    }

    updated = await service.update_deadline(
        deadline_id="dl-001",
        update_data = update_data,
        current_user_id="associate-456",
        is_attorney=False
    )
    assert updated.final_end_date == sample_deadline.auto_end_date + timedelta(days=2)
    assert updated.comment == "Court holiday on auto-end date."


@pytest.mark.asyncio
async def test_non_attorney_cannot_approve(service):
    update_data = {"status": Status.APPROVED}

    with pytest.raises(UnauthorizedActionError):
        await service.update_deadline(
            deadline_id="dl-001",
            update_data = update_data,
            current_user_id="associate-456",
            is_attorney=False
        )


@pytest.mark.asyncio
async def test_attorney_can_approve(service):
    update_data = {
        "status": Status.APPROVED,
        "attorney_id": "attorney-123"  # matches current user
    }

    updated = await service.update_deadline(
        deadline_id="dl-001",
        upupdate_datadate = update_data,
        current_user_id="attorney-123",
        is_attorney=True
    )
    assert updated.status == Status.APPROVED


@pytest.mark.asyncio
async def test_validate_requires_associate_confirmation(service):
    update_data = {"status": Status.VALIDATED}

    with pytest.raises(ValidationError, match="Associate must confirm"):
        await service.update_deadline(
            deadline_id="dl-001",
            update_data = update_data,
            current_user_id="associate-456",
            is_attorney=False
        )


@pytest.mark.asyncio
async def test_validate_succeeds_with_associate_confirmation(service):
    update_data = {"status": Status.VALIDATED, "associate_confirmed": True}

    updated = await service.update_deadline(
        deadline_id="dl-001",
        update_data = update_data,
        current_user_id="associate-456",
        is_attorney=False
    )
    assert updated.status == Status.VALIDATED
    assert updated.associate_confirmed is True


@pytest.mark.asyncio
async def test_gap_greater_than_1_requires_approval(service, sample_deadline):
    # Try to set a large GAP without approval
    large_gap_date = sample_deadline.auto_end_date + timedelta(days=3)
    update_data = {
        "final_end_date": large_gap_date,
        "comment": "Large deviation",
        "status": Status.VALIDATED  # not approved!
    }

    with pytest.raises(ValidationError, match="GAP > 1 day requires attorney approval"):
        await service.update_deadline(
            deadline_id="dl-001",
            update_data = update_data,
            current_user_id="associate-456",
            is_attorney=False
        )


# === TESTS: Dashboard Filtering ===

@pytest.mark.asyncio
async def test_list_deadlines_gap_positive_filter(service, sample_deadline):
    # First, create a deadline with GAP
    repo = service.repo
    gap_deadline = sample_deadline.copy()
    gap_deadline.id = "dl-gap"
    gap_deadline.final_end_date = sample_deadline.auto_end_date + timedelta(days=2)
    gap_deadline.comment = "Test gap"
    await repo.create(gap_deadline)

    # Now filter
    results = await service.list_deadlines_for_dashboard(status_filter="gap_positive")
    assert len(results) == 1
    assert results[0].id == "dl-gap"


@pytest.mark.asyncio
async def test_list_deadlines_print_fail_filter(service):
    results = await service.list_deadlines_for_dashboard(status_filter="print_fail")
    # Our sample has print_status="pass", so should be empty
    assert len(results) == 0

    # Add a FAIL deadline
    repo = service.repo
    fail_dl = (await repo.get_by_id("dl-001")).copy()
    fail_dl.id = "dl-fail"
    fail_dl.print_status = "fail"
    await repo.create(fail_dl)

    results = await service.list_deadlines_for_dashboard(status_filter="print_fail")
    assert len(results) == 1
    assert results[0].id == "dl-fail"


# === TESTS: Recalculation (Placeholder) ===

@pytest.mark.asyncio
async def test_recalculate_auto_end(service):
    new_date = await service.recalculate_auto_end(
        deadline_id="dl-001",
        start_date=date(2025, 10, 20),
        norm="ZPO §464",
        duration=14,
        duration_unit="days",
        weekdays_only=True,
        rollover_rule="next_workday"
    )
    # Should be start + 14 days, adjusted for weekends
    expected = date(2025, 11, 3)  # 2025-10-20 + 14 days = Nov 3 (Mon)
    assert new_date == expected