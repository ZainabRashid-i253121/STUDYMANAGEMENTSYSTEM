"""Data-transfer models for Data Access.

These are persistence-facing records, not business-rule implementations.
Date/time values are represented as ISO-8601 strings at this boundary.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class UserRecord:
    user_id: int
    email: str
    role: str
    is_active: bool


@dataclass
class TaskRecord:
    task_id: int
    user_id: int
    title: str
    description: Optional[str]
    deadline_at: Optional[str]
    completion_status: str
    completion_date: Optional[str]
    external_source_key: Optional[str]
    source_task_key: Optional[str]


@dataclass
class PriorityRecord:
    priority_id: int
    task_id: int
    priority_value: str
    calculated_at: str


@dataclass
class AvailabilityRecord:
    availability_id: int
    user_id: int
    available_from: str
    available_until: str


@dataclass
class ScheduledStudySessionRecord:
    scheduled_session_id: int
    schedule_id: int
    task_id: Optional[int]
    starts_at: str
    ends_at: str


@dataclass
class RecordedStudySessionRecord:
    recorded_session_id: int
    task_id: int
    session_date: str
    duration_seconds: int
    started_at: Optional[str]
    ended_at: Optional[str]


@dataclass
class StudyTimerRecord:
    timer_id: int
    task_id: int
    state: str
    accumulated_seconds: int
    current_started_at: Optional[str]
    paused_at: Optional[str]


@dataclass
class ReminderRecord:
    reminder_id: int
    user_id: int
    target_type: str
    target_record_id: int
    scheduled_for: str
    status: str


@dataclass
class StagedImportRecord:
    staged_import_id: int
    user_id: int
    external_source_key: str
    source_record_key: Optional[str]
    payload_json: str
    staging_status: str
    accepted_task_id: Optional[int]


@dataclass
class SyncLogRecord:
    sync_log_id: int
    user_id: int
    external_source_key: str
    outcome: str
    started_at: str
    completed_at: Optional[str]
