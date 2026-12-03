from sqlalchemy.ext.asyncio import AsyncSession

from app.category.model import Category
from app.limit import repository
from app.limit.model import Limit
from app.limit.schema import LimitResponse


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


async def list_limits(db: AsyncSession, user_id: int) -> list[LimitResponse]:
    limits = await repository.list_for_user(db, user_id)
    return [
        LimitResponse(
            category_id=limit.category_id,
            category_name=limit.category.name,
            yearly_limit=limit.yearly_limit,
            # No Claims exist yet; later tickets subtract the Claims that count against the limit.
            remaining_limit=limit.yearly_limit,
        )
        for limit in limits
    ]
