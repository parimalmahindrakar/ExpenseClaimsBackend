from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.limit.model import Limit


async def list_for_user(db: AsyncSession, user_id: int) -> list[Limit]:
    result = await db.scalars(select(Limit).where(Limit.user_id == user_id).order_by(Limit.category_id))
    return list(result.unique())


async def category_ids_for_user(db: AsyncSession, user_id: int) -> set[int]:
    return set(await db.scalars(select(Limit.category_id).where(Limit.user_id == user_id)))


async def add(db: AsyncSession, limit: Limit) -> Limit:
    db.add(limit)
    return limit


async def get_for_update(db: AsyncSession, user_id: int, category_id: int) -> Limit | None:
    result = await db.scalars(
        select(Limit)
        .where(Limit.user_id == user_id, Limit.category_id == category_id)
        .with_for_update(of=Limit)
    )
    return result.unique().one_or_none()
