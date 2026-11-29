"""Authentication service: registration and credential checking.

Owns users, authentication information and the Registered User role.
"""
from dataclasses import dataclass

from werkzeug.security import check_password_hash, generate_password_hash

from Data_Access import user_store
from Domain_Rules import credentials

REGISTERED_USER_ROLE = "Registered User"

# Used to spend comparable time when the email is unknown, so response timing
# does not reveal which emails are registered.
_DUMMY_HASH = generate_password_hash("not-a-real-password")


@dataclass(frozen=True)
class User:
    id: int
    email: str
    role: str


class AuthenticationError(Exception):
    pass


class MissingFieldsError(AuthenticationError):
    pass


class InvalidCredentialsError(AuthenticationError):
    pass


class EmailAlreadyRegisteredError(AuthenticationError):
    pass


class RegistrationInvalidError(AuthenticationError):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


def initialize():
    user_store.init_schema()


def _to_user(row):
    return User(id=row["id"], email=row["email"], role=row["role"])


def register_user(email, password):
    """Create an account. The role is always assigned here, never by the caller."""
    errors = credentials.validate_registration(email, password)
    if errors:
        raise RegistrationInvalidError(errors)

    normalized = credentials.normalize_email(email)
    password_hash = generate_password_hash(password)  # salted; plain text never stored
    try:
        user_id = user_store.create_user(normalized, password_hash, REGISTERED_USER_ROLE)
    except user_store.DuplicateEmailError as exc:
        raise EmailAlreadyRegisteredError(normalized) from exc
    return User(id=user_id, email=normalized, role=REGISTERED_USER_ROLE)


def authenticate(email, password):
    """Return the User for valid credentials, otherwise raise."""
    if not (email or "").strip() or not password:
        raise MissingFieldsError("Email and password are required.")

    row = user_store.find_by_email(credentials.normalize_email(email))
    if row is None:
        check_password_hash(_DUMMY_HASH, password)
        raise InvalidCredentialsError("Invalid email or password.")
    if not check_password_hash(row["password_hash"], password):
        raise InvalidCredentialsError("Invalid email or password.")
    return _to_user(row)


def get_user(user_id):
    row = user_store.find_by_id(user_id)
    return _to_user(row) if row else None
