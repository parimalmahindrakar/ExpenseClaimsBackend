from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_employee
from app.limit import service
from app.limit.schema import LimitResponse
from app.user.model import User

router = APIRouter(prefix="/limits", tags=["limits"])


@router.get("", response_model=list[LimitResponse])
async def my_limits(user: User = Depends(require_employee), db: AsyncSession = Depends(get_db)):
    return await service.list_limits(db, user.id)
