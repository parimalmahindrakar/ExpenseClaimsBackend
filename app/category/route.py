from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.category import service
from app.category.schema import CategoryResponse
from app.core.database import get_db
from app.core.deps import get_current_user

router = APIRouter(prefix="/categories", tags=["categories"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[CategoryResponse])
def list_categories(db: Session = Depends(get_db)):
    return service.list_categories(db)
