"""Persistence boundary for event processing and operation/recovery logs."""
from typing import Optional


class SQLiteEventAndOperationRepository:
    def __init__(self, connection_factory):
        self._connection_factory = connection_factory

    def append_event(self, event_id: str, event_type: str,
                     aggregate_type: str, aggregate_id: str,
                     payload_json: str) -> int:
        raise NotImplementedError

    def list_pending_events(self, limit: int):
        raise NotImplementedError

    def mark_event_processed(self, event_id: str, processed_at: str) -> None:
        raise NotImplementedError

    def record_event_failure(self, event_id: str, next_attempt_at: Optional[str],
                             error: str) -> None:
        raise NotImplementedError

    def log_operation(self, operation_type: str, outcome: str,
                      aggregate_type: Optional[str] = None,
                      aggregate_id: Optional[str] = None,
                      event_id: Optional[str] = None,
                      details: Optional[str] = None) -> int:
        raise NotImplementedError
