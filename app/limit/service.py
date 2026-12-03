from sqlalchemy.ext.asyncio import AsyncSession

from app.category.model import Category
from app.limit import repository
from app.limit.model import Limit


async def ensure_limits(db: AsyncSession, user_id: int, categories: list[Category]) -> None:
    """Give the user a Limit per Category they lack, copying the Category default.

    Stages the rows only; the caller commits, so sign-up stays one transaction.
    """
    existing = await repository.category_ids_for_user(db, user_id)
    for category in categories:
        if category.id not in existing:
            await repository.add(
                db, Limit(user_id=user_id, category_id=category.id, yearly_limit=category.default_yearly_limit)
            )


async def list_limits(db: AsyncSession, user_id: int) -> list[Limit]:
    return await repository.list_for_user(db, user_id)


async def lock_limit(db: AsyncSession, user_id: int, category_id: int) -> Limit | None:
    """The user's Limit for the Category, row-locked until the transaction ends."""
    return await repository.get_for_update(db, user_id, category_id)
