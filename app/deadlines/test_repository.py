# tests/deadlines/test_repository.py
"""
Unit tests for InMemoryDeadlineRepository.

Focus: correctness of CRUD, filtering, and validation.
Does NOT test business logic (that belongs in service/model tests).
"""

import pytest
from datetime import date, timedelta
from models import Deadline, DeliverySource, Status, Nachfrist
from repository import InMemoryDeadlineRepository


@pytest.fixture
def sample_deadline() -> Deadline:
    """Reusable valid Deadline instance."""
    return Deadline(
        id="dl-001",
        title="Berufungsfrist",
        norm="ZPO §464",
        case_number="AZ 123/2025",
        client="Muster GmbH",
        court="OGH",
        delivery_source=DeliverySource.ERV,
        start_date=date(2025, 10, 1),
        deadline_type="statutory",
        duration=14,
        duration_unit="days",
        weekdays_only=True,
        rollover_rule="next_workday",
        auto_end_date=date(2025, 10, 15),
        final_end_date=date(2025, 10, 15),
        nachfristen=[],
        comment=None,
        manual_override=False,
        status=Status.CALCULATED,
        print_status="pass",
        outlook_synced=False,
        attorney_id="attorney-01",
        associate_confirmed=False,
        last_modified="2025-10-20T10:00:00Z",
        proof_documents=[],
        dms_versions=[],
        timeline=["ingested", "parsed", "calculated"]
    )


@pytest.fixture
def repo() -> InMemoryDeadlineRepository:
    """Fresh repository per test."""
    return InMemoryDeadlineRepository()


@pytest.mark.asyncio
async def test_create_and_get(repo: InMemoryDeadlineRepository, sample_deadline: Deadline):
    # Act
    created = await repo.create(sample_deadline)
    retrieved = await repo.get_by_id("dl-001")

    # Assert
    assert created == sample_deadline
    assert retrieved == sample_deadline


@pytest.mark.asyncio
async def test_create_duplicate_raises(repo: InMemoryDeadlineRepository, sample_deadline: Deadline):
    # Arrange
    await repo.create(sample_deadline)

    # Act & Assert
    with pytest.raises(ValueError, match="already exists"):
        await repo.create(sample_deadline)


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_update_partial(repo: InMemoryDeadlineRepository, sample_deadline: Deadline):
    await repo.create(sample_deadline)
    # Change final_end by only 1 day → GAP = 1 → no approval needed
    updated = await repo.update("dl-001", {
        "final_end_date": date(2025, 10, 16),  # was 2025-10-15
        "comment": "Minor adjustment"
    })
    assert updated is not None
    assert updated.final_end_date == date(2025, 10, 16)


@pytest.mark.asyncio
async def test_update_requires_comment_on_gap(repo: InMemoryDeadlineRepository, sample_deadline: Deadline):
    # Arrange
    await repo.create(sample_deadline)

    # Act & Assert
    with pytest.raises(ValueError, match="Comment is required"):
        await repo.update("dl-001", {"final_end_date": date(2025, 10, 20)})  # no comment!


@pytest.mark.asyncio
async def test_list_all(repo: InMemoryDeadlineRepository, sample_deadline: Deadline):
    # Arrange
    await repo.create(sample_deadline)

    # Act
    results = await repo.list_deadlines()

    # Assert
    assert len(results) == 1
    assert results[0].id == "dl-001"


@pytest.mark.asyncio
async def test_list_search(repo: InMemoryDeadlineRepository, sample_deadline: Deadline):
    # Arrange
    await repo.create(sample_deadline)

    # Act
    results = await repo.list_deadlines(q="Muster")

    # Assert
    assert len(results) == 1
    assert "Muster" in results[0].client


@pytest.mark.asyncio
async def test_list_due_today(repo: InMemoryDeadlineRepository):
    # Arrange
    today = date.today()
    dl = Deadline(
        id="dl-today",
        title="Today's deadline",
        norm="EO §12",
        case_number="AZ 999/2025",
        client="Client A",
        court="LG Wien",
        delivery_source=DeliverySource.EMAIL,
        start_date=today - timedelta(days=10),
        deadline_type="relative",
        duration=10,
        duration_unit="days",
        weekdays_only=False,
        rollover_rule="next_workday",
        auto_end_date=today,
        final_end_date=today,
        nachfristen=[],
        comment=None,
        manual_override=False,
        status=Status.VALIDATED,
        print_status="pass",
        outlook_synced=False,
        attorney_id="attorney-01",
        associate_confirmed=True,
        last_modified="2025-10-20T10:00:00Z",
        proof_documents=[],
        dms_versions=[],
        timeline=["ingested", "parsed", "calculated", "validated"]
    )
    await repo.create(dl)

    # Act
    results = await repo.list_deadlines(due="today")

    # Assert
    assert len(results) == 1
    assert results[0].id == "dl-today"


@pytest.mark.asyncio
async def test_list_by_attorney(repo: InMemoryDeadlineRepository, sample_deadline: Deadline):
    # Arrange
    await repo.create(sample_deadline)

    # Act
    results = await repo.list_deadlines(attorney_id="attorney-01")

    # Assert
    assert len(results) == 1
    assert results[0].attorney_id == "attorney-01"


@pytest.mark.asyncio
async def test_list_by_status_enum(repo: InMemoryDeadlineRepository, sample_deadline: Deadline):
    # Arrange
    await repo.create(sample_deadline)

    # Act
    results = await repo.list_deadlines(status="calculated")

    # Assert
    assert len(results) == 1
    assert results[0].status == Status.CALCULATED