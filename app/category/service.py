from sqlalchemy.ext.asyncio import AsyncSession

from app.category import repository
from app.category.model import Category

SEED_CATEGORIES = [
    ("Health and fitness", 15000),
    ("Learning", 80000),
    ("Telephone reimbursement", 15000),
]


async def list_categories(db: AsyncSession) -> list[Category]:
    return await repository.list_all(db)


async def seed_categories(db: AsyncSession) -> None:
    for name, limit in SEED_CATEGORIES:
        if await repository.get_by_name(db, name) is None:
            await repository.add(db, Category(name=name, default_yearly_limit=limit))
    await repository.commit(db)
