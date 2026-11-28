from uuid import uuid4
from unittest.mock import MagicMock

from app.core.audit import record_audit_event
from app.domain.models import AuditEvent


def test_audit_event_uses_server_supplied_actor_and_minimal_metadata():
    db = MagicMock()
    actor_id = uuid4()
    entity_id = uuid4()

    record_audit_event(
        db,
        actor_owner_id=actor_id,
        event_type="claim.updated",
        entity_type="claim",
        entity_id=entity_id,
        metadata={"changed_fields": ["statement"]},
    )

    event = db.add.call_args.args[0]
    assert isinstance(event, AuditEvent)
    assert event.actor_owner_id == actor_id
    assert event.entity_type == "claim"
    assert event.entity_id == entity_id
    assert event.metadata_json == {"changed_fields": ["statement"]}
    assert event.event_type == "claim.updated"



def test_audit_event_metadata_uses_postgresql_jsonb():
    from sqlalchemy.dialects.postgresql import JSONB
    from app.domain.models import AuditEvent

    assert isinstance(AuditEvent.__table__.c.metadata.type, JSONB)
