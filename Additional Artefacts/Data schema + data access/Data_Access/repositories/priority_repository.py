"""Persistence boundary for Priority-owned task priority records."""
from typing import Optional, Sequence
from ..interfaces import PriorityRepository
from ..models import PriorityRecord


class SQLitePriorityRepository(PriorityRepository):
    def __init__(self, connection_factory):
        self._connection_factory = connection_factory

    def save_priority(self, task_id: int, priority_value: str,
                      calculated_at: str) -> None:
        raise NotImplementedError

    def get_for_task(self, task_id: int) -> Optional[PriorityRecord]:
        raise NotImplementedError

    def list_for_tasks(self, task_ids: Sequence[int]) -> Sequence[PriorityRecord]:
        raise NotImplementedError

    def delete_for_task(self, task_id: int) -> None:
        raise NotImplementedError
