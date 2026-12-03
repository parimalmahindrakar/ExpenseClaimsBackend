from sqlalchemy.orm import Session

from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.user import repository
from app.user.model import ADMIN, EMPLOYEE, User

# Hash compared against when the email is unknown, so timing doesn't reveal which emails exist.
_DUMMY_HASH = hash_password("not-a-real-password")


class InvalidCredentials(Exception):
    pass


def normalize_email(email: str) -> str:
    return email.strip().lower()


def login(db: Session, email: str, password: str) -> tuple[str, User]:
    user = repository.get_by_email(db, normalize_email(email))
    if user is None:
        verify_password(password, _DUMMY_HASH)
        raise InvalidCredentials
    if not verify_password(password, user.password_hash):
        raise InvalidCredentials
    return create_access_token(user.id), user


def user_from_token(db: Session, token: str) -> User | None:
    user_id = decode_access_token(token)
    return repository.get_by_id(db, user_id) if user_id is not None else None


SEED_USERS = [
    ("Admin One", "admin1@example.com", "admin123", ADMIN),
    ("Admin Two", "admin2@example.com", "admin123", ADMIN),
    ("Admin Three", "admin3@example.com", "admin123", ADMIN),
    ("Alice", "alice@example.com", "employee123", EMPLOYEE),
    ("Bob", "bob@example.com", "employee123", EMPLOYEE),
]


def seed_users(db: Session) -> None:
    for name, email, password, role in SEED_USERS:
        if repository.get_by_email(db, email) is None:
            repository.add(
                db, User(name=name, email=email, password_hash=hash_password(password), role=role)
            )
