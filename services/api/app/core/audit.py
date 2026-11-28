from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.domain.models import AuditEvent


def record_audit_event(
    db: Session,
    *,
    actor_owner_id: UUID,
    event_type: str,
    entity_type: str,
    entity_id: UUID,
    metadata: dict | None = None,
) -> None:
    """Stage an audit event in the caller's transaction.

    Callers must commit the domain mutation and event together. Never include
    user-authored text, evidence URLs, tokens, or other sensitive payloads.
    """
    db.add(
        AuditEvent(
            actor_owner_id=actor_owner_id,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            metadata_json=metadata or {},
        )
    )
