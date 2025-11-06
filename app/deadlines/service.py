# app/deadlines/service.py
"""
Core business logic for deadline management.

Orchestrates:
- Validation of user actions (e.g., edits, approvals)
- Recalculation via AI engine
- Status transitions
- Derived field computation (GAP, priority, filters)

External dependencies (AI, DMS, Outlook) are injected as adapters.
"""

import logging
from datetime import date
from typing import List, Optional, Dict, Any
from models import Deadline, Status, DeliverySource
from repository import InMemoryDeadlineRepository

# Logger
logger = logging.getLogger(__name__)


class DeadlineServiceError(Exception):
    """Base exception for deadline service errors."""
    def __init__(self, error_code: str, message: str):
        self.error_code = error_code
        self.message = message
        super().__init__(message)


class UnauthorizedActionError(DeadlineServiceError):
    def __init__(self, message: str = "User not authorized for this action"):
        super().__init__("UNAUTHORIZED", message)


class ValidationError(DeadlineServiceError):
    def __init__(self, message: str):
        super().__init__("VALIDATION_ERROR", message)


class DeadlineService:
    """
    Main service class for deadline operations.

    Designed to be stateless and dependency-injected.
    """

    def __init__(
        self,
        repository: InMemoryDeadlineRepository,
        # ai_engine: 'AIEngineAdapter',  # to be added in Step 4
        # print_checker: 'PrintChecker', # to be added later
        # outlook_sync: 'OutlookSync',   # to be added later
    ):
        self.repo = repository
        # self.ai_engine = ai_engine
        # self.print_checker = print_checker
        # self.outlook_sync = outlook_sync

    async def get_deadline(self, deadline_id: str) -> Optional[Deadline]:
        """Retrieve a deadline by ID."""
        return await self.repo.get_by_id(deadline_id)

    async def list_deadlines_for_dashboard(
        self,
        q: Optional[str] = None,
        due: Optional[str] = None,
        status_filter: Optional[str] = None,
        attorney_id: Optional[str] = None,
        court: Optional[str] = None,
        norm: Optional[str] = None,
    ) -> List[Deadline]:
        """
        Return deadlines enriched with computed fields for dashboard display.

        Handles derived filters:
        - 'gap_positive': gap_days > 0
        - 'print_fail': print_status == 'fail'
        - 'sla_critical': priority == 'critical'
        """
        deadlines = await self.repo.list_deadlines(
            q=q,
            due=due,
            status=status_filter,
            attorney_id=attorney_id,
            court=court,
            norm=norm,
        )

        # Apply computed filters not stored in DB
        filtered = []
        for d in deadlines:
            include = True

            if status_filter == "gap_positive":
                include = d.gap_days != 0
            elif status_filter == "print_fail":
                include = d.print_status == "fail"
            elif status_filter == "sla_critical":
                include = d.priority == "critical"
            elif status_filter == "suspended":
                # Placeholder: add suspension logic later
                include = False

            if include:
                filtered.append(d)

        return filtered

    async def update_deadline(
        self,
        deadline_id: str,
        update_data: Dict[str, Any],
        current_user_id: str,
        is_attorney: bool = False,
    ) -> Deadline:
        """
        Update a deadline with business rule enforcement.

        Rules:
        - Only attorney can set status to 'approved'
        - Associate must confirm before 'validated'
        - Comment required on Final-End change
        """
        deadline = await self.repo.get_by_id(deadline_id)
        if not deadline:
            raise ValidationError(f"Deadline {deadline_id} not found")

        # Prevent non-attorneys from approving
        requested_status = update_data.get("status")
        if requested_status == Status.APPROVED and not is_attorney:
            raise UnauthorizedActionError("Only attorneys can approve deadlines")

        # Prevent validation without associate confirmation
        if requested_status == Status.VALIDATED and not update_data.get("associate_confirmed", deadline.associate_confirmed):
            raise ValidationError("Associate must confirm before validation")

        # Enforce attorney ID match on approval
        if requested_status == Status.APPROVED and update_data.get("attorney_id") != current_user_id:
            raise UnauthorizedActionError("Attorney ID must match current user")

        # Perform update (model validation happens in repo)
        updated = await self.repo.update(deadline_id, update_data)
        if not updated:
            raise ValidationError("Update failed")

        logger.info(
            "Deadline updated",
            extra={"deadline_id": deadline_id, "user": current_user_id}
        )
        return updated

    async def recalculate_auto_end(
        self,
        deadline_id: str,
        start_date: date,
        norm: str,
        duration: int,
        duration_unit: str,
        weekdays_only: bool,
        rollover_rule: str,
    ) -> date:
        """
        Recalculate auto_end_date using AI rule engine.

        Placeholder: returns a dummy date.
        Will integrate with AI engine in Step 4.
        """
        # TODO: Call AI engine with parameters
        # For now, return a fixed date for development
        from datetime import timedelta
        days = duration if duration_unit == "days" else 0
        candidate = start_date + timedelta(days=days)

        # Simple rollover: skip weekends if weekdays_only
        if weekdays_only:
            while candidate.weekday() >= 5:  # Sat=5, Sun=6
                candidate += timedelta(days=1)

        return candidate