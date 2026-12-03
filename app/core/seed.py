from sqlalchemy.ext.asyncio import AsyncSession

from app.category import service as category_service
from app.limit import service as limit_service
from app.user import service as user_service


async def seed_all(db: AsyncSession) -> None:
    """Idempotent: safe to run on every startup."""
    await category_service.seed_categories(db)
    await user_service.seed_users(db)
    categories = await category_service.list_categories(db)
    for employee in await user_service.list_employees(db):
        await limit_service.ensure_limits(db, employee.id, categories)
    await user_service.commit(db)
