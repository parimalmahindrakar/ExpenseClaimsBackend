from datetime import datetime

from pydantic import BaseModel, Field, StrictInt, field_validator


class ClaimCreate(BaseModel):
    category_id: StrictInt
    amount: StrictInt = Field(ge=1, description="Whole rupees, at least 1")
    description: str = Field(max_length=500)

    @field_validator("description")
    @classmethod
    def description_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Description is required")
        return value


class ClaimResponse(BaseModel):
    id: int
    category_id: int
    category_name: str
    amount: int
    description: str
    status: str
    created_at: datetime
