"""Persistence boundary for staged imports and synchronization logs."""
from typing import Optional, Sequence
from ..interfaces import ExternalIntegrationRepository
from ..models import StagedImportRecord, SyncLogRecord


class SQLiteExternalIntegrationRepository(ExternalIntegrationRepository):
    def __init__(self, connection_factory):
        self._connection_factory = connection_factory

    def create_staged_import(self, user_id: int, external_source_key: str,
                             source_record_key: Optional[str],
                             payload_json: str) -> int:
        raise NotImplementedError

    def get_staged_import(self, staged_import_id: int) -> Optional[StagedImportRecord]:
        raise NotImplementedError

    def update_staging_status(self, staged_import_id: int, status: str,
                              accepted_task_id: Optional[int] = None) -> None:
        raise NotImplementedError

    def create_sync_log(self, user_id: int, external_source_key: str,
                        started_at: str) -> int:
        raise NotImplementedError

    def complete_sync_log(self, sync_log_id: int, outcome: str,
                          completed_at: str, details: Optional[str]) -> None:
        raise NotImplementedError

    def list_sync_logs(self, user_id: int) -> Sequence[SyncLogRecord]:
        raise NotImplementedError
