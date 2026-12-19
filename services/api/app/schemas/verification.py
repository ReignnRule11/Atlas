from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ReviewSubmissionRead(BaseModel):
    target_type: Literal["claim", "evidence"]
    target_id: UUID
    status: str


class VerificationDecisionCreate(BaseModel):
    decision: Literal["verified", "rejected", "needs_changes", "revoked"]
    rationale: str = Field(min_length=10, max_length=2000)

    @field_validator("rationale")
    @classmethod
    def normalize_rationale(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 10:
            raise ValueError("Rationale must contain at least 10 non-whitespace characters")
        return value


class VerificationDecisionRead(BaseModel):
    id: UUID
    reviewer_owner_id: UUID
    claim_id: UUID | None
    evidence_id: UUID | None
    decision: str
    rationale: str
    decided_at: datetime

    model_config = {"from_attributes": True}
