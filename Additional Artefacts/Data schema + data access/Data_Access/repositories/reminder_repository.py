"""Persistence boundary for Reminder-owned preferences, rules, and notifications."""
from typing import Sequence
from ..interfaces import ReminderRepository
from ..models import ReminderRecord


class SQLiteReminderRepository(ReminderRepository):
    def __init__(self, connection_factory):
        self._connection_factory = connection_factory

    def save_preferences(self, user_id: int, enabled: bool) -> int:
        raise NotImplementedError

    def save_rule(self, preference_id: int, target_type: str,
                  lead_minutes: int, is_enabled: bool) -> int:
        raise NotImplementedError

    def list_rules(self, preference_id: int):
        raise NotImplementedError

    def create_reminder(self, user_id: int, target_type: str,
                        target_record_id: int, scheduled_for: str) -> int:
        raise NotImplementedError

    def list_pending(self, user_id: int) -> Sequence[ReminderRecord]:
        raise NotImplementedError

    def update_status(self, reminder_id: int, status: str) -> None:
        raise NotImplementedError

    def cancel_for_target(self, target_type: str, target_record_id: int) -> int:
        raise NotImplementedError
