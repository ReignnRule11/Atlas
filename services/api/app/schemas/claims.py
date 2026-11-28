from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ClaimCreate(BaseModel):
    statement: str = Field(min_length=1, max_length=500)
    description: str | None = None

    @field_validator("statement")
    @classmethod
    def normalize_statement(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Claim statement cannot be blank")
        return value


class ClaimRead(BaseModel):
    id: UUID
    statement: str
    description: str | None
    source: str
    verification_status: str
    visibility: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
