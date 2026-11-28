from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AuditEventRead(BaseModel):
    id: UUID
    event_type: str
    entity_type: str
    entity_id: UUID
    metadata_json: dict
    occurred_at: datetime

    model_config = ConfigDict(from_attributes=True)
