from datetime import datetime
from typing import Literal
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


class ClaimUpdate(BaseModel):
    statement: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = None

    @field_validator("statement")
    @classmethod
    def normalize_statement(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Claim statement cannot be null")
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


class ClaimLinkCreate(BaseModel):
    target_type: Literal["evidence", "skill", "project"]
    target_id: UUID
    relationship_type: str

    @field_validator("relationship_type")
    @classmethod
    def validate_relationship(cls, value: str) -> str:
        allowed = {"supports", "demonstrates", "associated_with", "contributes_to"}
        if value not in allowed:
            raise ValueError("Unsupported relationship type")
        return value


class ClaimLinkRead(BaseModel):
    target_type: Literal["evidence", "skill", "project"]
    target_id: UUID
    relationship_type: str
