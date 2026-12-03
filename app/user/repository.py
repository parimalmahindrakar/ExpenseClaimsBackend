from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.user.model import User


async def get_by_email(db: AsyncSession, email: str) -> User | None:
    return await db.scalar(select(User).where(User.email == email))


async def get_by_id(db: AsyncSession, user_id: int) -> User | None:
    return await db.get(User, user_id)


async def list_by_role(db: AsyncSession, role: str) -> list[User]:
    return list(await db.scalars(select(User).where(User.role == role).order_by(User.id)))


async def add(db: AsyncSession, user: User) -> User:
    """Stages the user and assigns its id; the caller decides when to commit."""
    db.add(user)
    await db.flush()
    return user


async def commit(db: AsyncSession) -> None:
    await db.commit()


async def rollback(db: AsyncSession) -> None:
    await db.rollback()
