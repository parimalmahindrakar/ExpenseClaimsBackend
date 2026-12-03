from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.category import service
from app.category.schema import CategoryResponse
from app.core.database import get_db
from app.core.deps import get_current_user

router = APIRouter(prefix="/categories", tags=["categories"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[CategoryResponse])
async def list_categories(db: AsyncSession = Depends(get_db)):
    return await service.list_categories(db)
