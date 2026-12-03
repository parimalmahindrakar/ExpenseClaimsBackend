from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.category.model import Category
from app.core.database import Base


class Limit(Base):
    """An Employee's Yearly limit for one Category, copied from the Category default at sign-up."""

    __tablename__ = "limits"
    __table_args__ = (UniqueConstraint("user_id", "category_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    yearly_limit: Mapped[int]

    category: Mapped[Category] = relationship(lazy="joined")
