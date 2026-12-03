from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.user import repository
from app.user.model import ADMIN, EMPLOYEE, User


class InvalidCredentials(Exception):
    pass


_dummy_hash_cache: list[str] = []


async def _dummy_hash() -> str:
    # Compared against when the email is unknown, so timing doesn't reveal which emails exist.
    if not _dummy_hash_cache:
        _dummy_hash_cache.append(await hash_password("not-a-real-password"))
    return _dummy_hash_cache[0]


def normalize_email(email: str) -> str:
    return email.strip().lower()


async def login(db: AsyncSession, email: str, password: str) -> tuple[str, User]:
    user = await repository.get_by_email(db, normalize_email(email))
    if user is None:
        await verify_password(password, await _dummy_hash())
        raise InvalidCredentials
    if not await verify_password(password, user.password_hash):
        raise InvalidCredentials
    return create_access_token(user.id), user


async def user_from_token(db: AsyncSession, token: str) -> User | None:
    user_id = decode_access_token(token)
    return await repository.get_by_id(db, user_id) if user_id is not None else None


SEED_USERS = [
    ("Admin One", "admin1@example.com", "admin123", ADMIN),
    ("Admin Two", "admin2@example.com", "admin123", ADMIN),
    ("Admin Three", "admin3@example.com", "admin123", ADMIN),
    ("Alice", "alice@example.com", "employee123", EMPLOYEE),
    ("Bob", "bob@example.com", "employee123", EMPLOYEE),
]


async def seed_users(db: AsyncSession) -> None:
    for name, email, password, role in SEED_USERS:
        if await repository.get_by_email(db, email) is None:
            await repository.add(
                db,
                User(name=name, email=email, password_hash=await hash_password(password), role=role),
            )
