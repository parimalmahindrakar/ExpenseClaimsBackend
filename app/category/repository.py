from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.category.model import Category


async def get_by_name(db: AsyncSession, name: str) -> Category | None:
    return await db.scalar(select(Category).where(Category.name == name))


async def list_all(db: AsyncSession) -> list[Category]:
    return list(await db.scalars(select(Category).order_by(Category.id)))


async def add(db: AsyncSession, category: Category) -> Category:
    db.add(category)
    await db.flush()
    return category


async def commit(db: AsyncSession) -> None:
    await db.commit()
