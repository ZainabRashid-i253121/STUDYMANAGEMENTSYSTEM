"""Persistence boundary for Task Management-owned tasks and recorded study time."""
from typing import Optional, Sequence
from ..interfaces import TaskRepository, RecordedStudySessionRepository, StudyTimerRepository
from ..models import TaskRecord, RecordedStudySessionRecord, StudyTimerRecord


class SQLiteTaskRepository(TaskRepository):
    def __init__(self, connection_factory):
        self._connection_factory = connection_factory

    def create_from_validated_import(self, user_id: int, title: str,
                                     description: Optional[str],
                                     deadline_at: Optional[str],
                                     external_source_key: str,
                                     source_task_key: Optional[str]) -> int:
        raise NotImplementedError

    def get_by_id(self, user_id: int, task_id: int) -> Optional[TaskRecord]:
        raise NotImplementedError

    def list_for_user(self, user_id: int,
                      completion_status: Optional[str] = None) -> Sequence[TaskRecord]:
        raise NotImplementedError

    def update_deadline(self, user_id: int, task_id: int,
                        deadline_at: Optional[str]) -> None:
        raise NotImplementedError

    def update_completion(self, user_id: int, task_id: int,
                          status: str, completion_date: Optional[str]) -> None:
        raise NotImplementedError

    def delete(self, user_id: int, task_id: int) -> None:
        raise NotImplementedError


class SQLiteRecordedStudySessionRepository(RecordedStudySessionRepository):
    def __init__(self, connection_factory):
        self._connection_factory = connection_factory

    def create(self, task_id: int, session_date: str, duration_seconds: int,
               started_at: Optional[str], ended_at: Optional[str]) -> int:
        raise NotImplementedError

    def get_by_id(self, recorded_session_id: int) -> Optional[RecordedStudySessionRecord]:
        raise NotImplementedError

    def list_for_task(self, task_id: int) -> Sequence[RecordedStudySessionRecord]:
        raise NotImplementedError

    def total_seconds_for_task(self, task_id: int) -> int:
        raise NotImplementedError


class SQLiteStudyTimerRepository(StudyTimerRepository):
    def __init__(self, connection_factory):
        self._connection_factory = connection_factory

    def create(self, task_id: int, state: str, accumulated_seconds: int,
               current_started_at: Optional[str], paused_at: Optional[str]) -> int:
        raise NotImplementedError

    def get_by_id(self, timer_id: int) -> Optional[StudyTimerRecord]:
        raise NotImplementedError

    def list_for_task(self, task_id: int) -> Sequence[StudyTimerRecord]:
        raise NotImplementedError

    def update_state(self, timer_id: int, state: str, accumulated_seconds: int,
                     current_started_at: Optional[str], paused_at: Optional[str]) -> None:
        raise NotImplementedError

    def delete(self, timer_id: int) -> None:
        raise NotImplementedError
