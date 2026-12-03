from sqlalchemy.ext.asyncio import AsyncSession

from app.category import service as category_service
from app.user import service as user_service


async def seed_all(db: AsyncSession) -> None:
    """Idempotent: safe to run on every startup."""
    await category_service.seed_categories(db)
    await user_service.seed_users(db)
