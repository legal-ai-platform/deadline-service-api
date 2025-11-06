# app/deadlines/repository.py
"""
In-memory repository for Deadline entities.

This is a temporary implementation for development.
In production, replace with a database-backed repository (e.g., PostgreSQL).

All methods are async to align with FastAPI's async pattern,
even though in-memory operations are synchronous.
"""

import asyncio
from datetime import date
from typing import List, Optional, Dict, Any
from models import Deadline, Status


class InMemoryDeadlineRepository:
    """
    Async-compatible in-memory repository for deadlines.

    Provides basic CRUD and list operations with filtering.
    Thread-safe for single-process use (not for production concurrency).
    """

    def __init__(self):
        # Internal storage: {deadline_id: Deadline}
        self._store: Dict[str, Deadline] = {}
        # Lock to simulate atomicity (optional for dev)
        self._lock = asyncio.Lock()

    async def create(self, deadline: Deadline) -> Deadline:
        """Create a new deadline."""
        async with self._lock:
            if deadline.id in self._store:
                raise ValueError(f"Deadline with id {deadline.id} already exists")
            self._store[deadline.id] = deadline
            return deadline

    async def get_by_id(self, deadline_id: str) -> Optional[Deadline]:
        """Retrieve a deadline by ID."""
        return self._store.get(deadline_id)

    async def update(self, deadline_id: str, update_data: Dict[str, Any]) -> Optional[Deadline]:
        """
        Partially update a deadline by ID.
        Only specified fields are updated; model validation runs on full object.
        """
        async with self._lock:
            existing = self._store.get(deadline_id)
            if not existing:
                return None
            
            updated_deadline = existing.model_copy(update=update_data)

    async def list_deadlines(
        self,
        q: Optional[str] = None,
        due: Optional[str] = None,
        status: Optional[str] = None,
        attorney_id: Optional[str] = None,
        team_id: Optional[str] = None,  # reserved for future
        court: Optional[str] = None,
        norm: Optional[str] = None,
    ) -> List[Deadline]:
        """
        List deadlines with optional filtering.

        Supports:
        - Full-text search (`q`) over title, case_number, client, court
        - Due filters: "today", "3d", "7d"
        - Status, attorney, court, norm
        """
        results = list(self._store.values())

        # Full-text search
        if q:
            q_lower = q.lower()
            results = [
                d for d in results
                if q_lower in d.title.lower()
                or q_lower in d.case_number.lower()
                or q_lower in d.client.lower()
                or q_lower in d.court.lower()
            ]

        # Due filters
        today = date.today()
        if due == "today":
            results = [d for d in results if d.final_end_date == today]
        elif due == "3d":
            results = [d for d in results if (d.final_end_date - today).days <= 3]
        elif due == "7d":
            results = [d for d in results if (d.final_end_date - today).days <= 7]

        # Status
        if status:
            # Map UI status labels to internal enum if needed
            status_map = {
                "unconfirmed": [Status.INGESTED, Status.PARSED, Status.CALCULATED],
                "print_fail": None,  # handled at service layer (requires DMS check)
                "gap_positive": None,  # computed, not stored
                "sla_critical": None,  # derived from priority
                "suspended": None,  # not yet modeled
            }
            if status in status_map:
                allowed = status_map[status]
                if allowed is not None:
                    results = [d for d in results if d.status in allowed]
            else:
                # Assume direct status match
                try:
                    enum_val = Status(status)
                    results = [d for d in results if d.status == enum_val]
                except ValueError:
                    pass  # ignore invalid status

        # Attorney
        if attorney_id:
            results = [d for d in results if d.attorney_id == attorney_id]

        # Court
        if court:
            results = [d for d in results if d.court.lower() == court.lower()]

        # Norm
        if norm:
            results = [d for d in results if norm.lower() in d.norm.lower()]

        return results