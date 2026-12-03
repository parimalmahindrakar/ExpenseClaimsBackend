from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.claim import service
from app.claim.schema import ClaimCreate, ClaimResponse
from app.core.database import get_db
from app.core.deps import require_employee
from app.user.model import User

router = APIRouter(prefix="/claims", tags=["claims"])


@router.post("", response_model=ClaimResponse, status_code=status.HTTP_201_CREATED)
async def submit_claim(
    body: ClaimCreate, user: User = Depends(require_employee), db: AsyncSession = Depends(get_db)
):
    try:
        return await service.submit_claim(db, user, body.category_id, body.amount, body.description)
    except service.CategoryNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")
    except service.LimitExceeded as exc:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Amount exceeds your remaining limit of {exc.remaining} for this category",
        )


@router.get("", response_model=list[ClaimResponse])
async def my_claims(user: User = Depends(require_employee), db: AsyncSession = Depends(get_db)):
    return await service.list_my_claims(db, user)
