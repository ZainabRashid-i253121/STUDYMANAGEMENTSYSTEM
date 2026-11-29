"""Domain rules for registration input, enforced before anything is persisted."""
import re

EMAIL_MAX_LENGTH = 254
PASSWORD_MIN_LENGTH = 8   # assumption: the PRD sets no password policy yet
PASSWORD_MAX_LENGTH = 128  # bounds the work done by the password hasher

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(email):
    return (email or "").strip().lower()


def validate_registration(email, password):
    """Return a list of human-readable problems; an empty list means valid."""
    errors = []
    email = normalize_email(email)
    password = password or ""

    if not email:
        errors.append("Email is required.")
    elif len(email) > EMAIL_MAX_LENGTH or not _EMAIL_PATTERN.match(email):
        errors.append("Enter a valid email address.")

    if not password.strip():
        errors.append("Password is required.")
    elif len(password) < PASSWORD_MIN_LENGTH:
        errors.append(f"Password must be at least {PASSWORD_MIN_LENGTH} characters.")
    elif len(password) > PASSWORD_MAX_LENGTH:
        errors.append(f"Password must be at most {PASSWORD_MAX_LENGTH} characters.")

    return errors
