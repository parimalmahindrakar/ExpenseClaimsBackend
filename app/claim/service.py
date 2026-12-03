from sqlalchemy.ext.asyncio import AsyncSession

from app.claim import repository
from app.claim.model import Claim
from app.claim.schema import ClaimResponse
from app.limit import service as limit_service
from app.limit.schema import LimitResponse
from app.user.model import User


class CategoryNotFound(Exception):
    pass


class LimitExceeded(Exception):
    def __init__(self, remaining: int):
        self.remaining = remaining


def _to_response(claim: Claim) -> ClaimResponse:
    return ClaimResponse(
        id=claim.id,
        category_id=claim.category_id,
        category_name=claim.category.name,
        amount=claim.amount,
        description=claim.description,
        status=claim.status,
        created_at=claim.created_at,
    )


async def submit_claim(
    db: AsyncSession, user: User, category_id: int, amount: int, description: str
) -> ClaimResponse:
    # Lock this Employee's Limit row for the Category until commit, so two simultaneous
    # submissions are checked one after the other and cannot together exceed the limit.
    limit = await limit_service.lock_limit(db, user.id, category_id)
    if limit is None:
        raise CategoryNotFound
    remaining = limit.yearly_limit - await repository.consumed_amount(db, user.id, category_id)
    if amount > remaining:
        raise LimitExceeded(remaining)
    claim = await repository.add(
        db,
        Claim(user_id=user.id, category=limit.category, amount=amount, description=description),
    )
    await repository.commit(db)
    return _to_response(claim)


async def list_my_claims(db: AsyncSession, user: User) -> list[ClaimResponse]:
    return [_to_response(claim) for claim in await repository.list_for_user(db, user.id)]


async def remaining_limits(db: AsyncSession, user: User) -> list[LimitResponse]:
    limits = await limit_service.list_limits(db, user.id)
    consumed = await repository.consumed_by_category(db, user.id)
    return [
        LimitResponse(
            category_id=limit.category_id,
            category_name=limit.category.name,
            yearly_limit=limit.yearly_limit,
            remaining_limit=limit.yearly_limit - consumed.get(limit.category_id, 0),
        )
        for limit in limits
    ]
