from sqlalchemy.orm import Session

from app.category import service as category_service
from app.user import service as user_service


def seed_all(db: Session) -> None:
    """Idempotent: safe to run on every startup."""
    category_service.seed_categories(db)
    user_service.seed_users(db)
