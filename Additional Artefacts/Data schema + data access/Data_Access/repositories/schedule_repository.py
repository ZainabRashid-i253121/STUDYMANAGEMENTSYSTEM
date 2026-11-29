"""Persistence boundary for Schedule-owned availability and planned sessions."""
from typing import Optional, Sequence
from ..interfaces import ScheduleRepository
from ..models import AvailabilityRecord, ScheduledStudySessionRecord


class SQLiteScheduleRepository(ScheduleRepository):
    def __init__(self, connection_factory):
        self._connection_factory = connection_factory

    def create_schedule(self, user_id: int) -> int:
        raise NotImplementedError

    def get_schedule(self, user_id: int, schedule_id: int):
        raise NotImplementedError

    def create_availability(self, user_id: int, available_from: str,
                            available_until: str) -> int:
        raise NotImplementedError

    def update_availability(self, user_id: int, availability_id: int,
                            available_from: str, available_until: str) -> None:
        raise NotImplementedError

    def list_availability(self, user_id: int) -> Sequence[AvailabilityRecord]:
        raise NotImplementedError

    def create_session(self, schedule_id: int, task_id: Optional[int],
                       starts_at: str, ends_at: str) -> int:
        raise NotImplementedError

    def get_session(self, schedule_id: int,
                    scheduled_session_id: int) -> Optional[ScheduledStudySessionRecord]:
        raise NotImplementedError

    def list_sessions(self, schedule_id: int) -> Sequence[ScheduledStudySessionRecord]:
        raise NotImplementedError

    def update_session(self, scheduled_session_id: int,
                       starts_at: str, ends_at: str) -> None:
        raise NotImplementedError

    def delete_session(self, scheduled_session_id: int) -> None:
        raise NotImplementedError
