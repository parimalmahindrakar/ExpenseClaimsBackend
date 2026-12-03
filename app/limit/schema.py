from pydantic import BaseModel


class LimitResponse(BaseModel):
    category_id: int
    category_name: str
    yearly_limit: int
    remaining_limit: int
