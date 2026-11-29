"""Persistence boundary for Authentication and Authorization."""
from typing import Optional
from ..interfaces import UserRepository
from ..models import UserRecord


class SQLiteUserRepository(UserRepository):
    def __init__(self, connection_factory):
        self._connection_factory = connection_factory

    def create_user(self, email: str) -> int:
        raise NotImplementedError

    def get_by_id(self, user_id: int) -> Optional[UserRecord]:
        raise NotImplementedError

    def get_by_email(self, email: str) -> Optional[UserRecord]:
        raise NotImplementedError

    def update_active_status(self, user_id: int, is_active: bool) -> None:
        raise NotImplementedError
