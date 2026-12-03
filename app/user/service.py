from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.category import service as category_service
from app.limit import service as limit_service
from app.user import repository
from app.user.model import ADMIN, EMPLOYEE, User


class InvalidCredentials(Exception):
    pass


class EmailAlreadyRegistered(Exception):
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


async def signup(db: AsyncSession, name: str, email: str, password: str) -> tuple[str, User]:
    email = normalize_email(email)
    if await repository.get_by_email(db, email) is not None:
        raise EmailAlreadyRegistered
    try:
        user = await repository.add(
            db, User(name=name, email=email, password_hash=await hash_password(password), role=EMPLOYEE)
        )
        categories = await category_service.list_categories(db)
        await limit_service.ensure_limits(db, user.id, categories)
        await repository.commit(db)
    except IntegrityError:
        # Lost a race with a concurrent sign-up for the same email.
        await repository.rollback(db)
        raise EmailAlreadyRegistered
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
    await repository.commit(db)


async def list_employees(db: AsyncSession) -> list[User]:
    return await repository.list_by_role(db, EMPLOYEE)


async def commit(db: AsyncSession) -> None:
    await repository.commit(db)
