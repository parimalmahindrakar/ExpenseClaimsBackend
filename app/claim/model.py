from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.category.model import Category
from app.core.database import Base

PENDING = "pending"
APPROVED = "approved"
REJECTED = "rejected"
PAID = "paid"

# Claims in these statuses use up the Yearly limit; a Rejected Claim releases its Amount.
LIMIT_CONSUMING = (PENDING, APPROVED, PAID)


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    amount: Mapped[int]
    description: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), default=PENDING, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    category: Mapped[Category] = relationship(lazy="joined")
