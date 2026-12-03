from sqlalchemy.orm import Session

from app.category import repository
from app.category.model import Category

SEED_CATEGORIES = [
    ("Health and fitness", 15000),
    ("Learning", 80000),
    ("Telephone reimbursement", 15000),
]


def list_categories(db: Session) -> list[Category]:
    return repository.list_all(db)


def seed_categories(db: Session) -> None:
    for name, limit in SEED_CATEGORIES:
        if repository.get_by_name(db, name) is None:
            repository.add(db, Category(name=name, default_yearly_limit=limit))
