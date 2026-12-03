from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.claim.model import LIMIT_CONSUMING, Claim


async def add(db: AsyncSession, claim: Claim) -> Claim:
    db.add(claim)
    await db.flush()
    return claim


async def commit(db: AsyncSession) -> None:
    await db.commit()


async def list_for_user(db: AsyncSession, user_id: int) -> list[Claim]:
    result = await db.scalars(
        select(Claim).where(Claim.user_id == user_id).order_by(Claim.created_at.desc(), Claim.id.desc())
    )
    return list(result.unique())


async def consumed_amount(db: AsyncSession, user_id: int, category_id: int) -> int:
    total = await db.scalar(
        select(func.coalesce(func.sum(Claim.amount), 0)).where(
            Claim.user_id == user_id,
            Claim.category_id == category_id,
            Claim.status.in_(LIMIT_CONSUMING),
        )
    )
    return int(total)


async def consumed_by_category(db: AsyncSession, user_id: int) -> dict[int, int]:
    rows = await db.execute(
        select(Claim.category_id, func.sum(Claim.amount))
        .where(Claim.user_id == user_id, Claim.status.in_(LIMIT_CONSUMING))
        .group_by(Claim.category_id)
    )
    return {category_id: int(total) for category_id, total in rows}
