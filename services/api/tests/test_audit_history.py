from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.domain.models import AuditEvent
from app.routes.audit import list_my_audit_events


def test_audit_history_filters_by_authenticated_owner_and_paginates():
    owner_id = uuid4()
    events = [
        AuditEvent(
            id=uuid4(),
            actor_owner_id=owner_id,
            event_type="claim.updated",
            entity_type="claim",
            entity_id=uuid4(),
            metadata_json={"changed_fields": ["statement"]},
            occurred_at=datetime.now(timezone.utc),
        )
    ]
    db = MagicMock()
    query = db.query.return_value
    query.filter.return_value = query
    query.order_by.return_value = query
    query.offset.return_value = query
    query.limit.return_value = query
    query.all.return_value = events

    result = list_my_audit_events(limit=20, offset=10, owner_id=owner_id, db=db)

    assert result == events
    filter_expression = str(query.filter.call_args.args[0])
    assert "actor_owner_id" in filter_expression
    assert query.offset.call_args.args == (10,)
    assert query.limit.call_args.args == (20,)
    assert query.order_by.call_count == 1
    assert len(query.order_by.call_args.args) == 2


def test_audit_history_returns_empty_list_when_owner_has_no_events():
    owner_id = uuid4()
    db = MagicMock()
    query = db.query.return_value
    query.filter.return_value = query
    query.order_by.return_value = query
    query.offset.return_value = query
    query.limit.return_value = query
    query.all.return_value = []

    assert list_my_audit_events(limit=50, offset=0, owner_id=owner_id, db=db) == []


@pytest.mark.parametrize("limit,offset", [(0, 0), (101, 0), (10, -1), (10, 10001)])
def test_audit_history_rejects_out_of_bounds_pagination(limit, offset):
    with pytest.raises(HTTPException):
        list_my_audit_events(limit=limit, offset=offset, owner_id=uuid4(), db=MagicMock())
