"""
Domain Rules Skeleton (The Referee).
DO NOT IMPLEMENT YET. Implement inside respective slices.
"""

class DomainRuleViolation(Exception):
    """Raised when a business rule (BR) is broken."""
    pass

def enforce_completion_preserves_deadline(task, new_status):
    """
    BR-06 & FR-13.6: Completing a task must never delete it or change its original deadline.
    """
    # TODO: Implement in Task Completion slice (Person A).
    raise NotImplementedError("Rule will be implemented in Task Completion slice.")

def enforce_completed_tasks_excluded_from_priority(task):
    """
    FR-13.7 & BR-06: Completed tasks are excluded from Task Priority calculations.
    """
    # TODO: Implement in Priority slice (Person B).
    raise NotImplementedError("Rule will be implemented in Priority slice.")

def enforce_timer_does_not_change_priority_or_deadline(task, timer_action):
    """
    BR-07 & FR-15.6: Recording study time shall not modify Task Priority or deadline.
    """
    # TODO: Implement in Timer slice (Person C).
    raise NotImplementedError("Rule will be implemented in Timer slice.")

def enforce_reminder_follows_event(event, reminder_action):
    """
    BR-08: Reminders update on reschedule, cancel on completion.
    """
    # TODO: Implement in Reminder slice (Person C).
    raise NotImplementedError("Rule will be implemented in Reminder slice.")

def enforce_import_failure_is_not_success(import_result):
    """
    FR-01.3: Failed or incomplete imports must never be shown as successful.
    """
    # TODO: Implement in External Integration slice (Person D).
    raise NotImplementedError("Rule will be implemented in Integration slice.")