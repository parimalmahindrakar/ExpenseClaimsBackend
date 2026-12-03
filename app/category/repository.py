from sqlalchemy import select
from sqlalchemy.orm import Session

from app.category.model import Category


def get_by_name(db: Session, name: str) -> Category | None:
    return db.scalar(select(Category).where(Category.name == name))


def list_all(db: Session) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.id)))


def add(db: Session, category: Category) -> Category:
    db.add(category)
    db.commit()
    return category
