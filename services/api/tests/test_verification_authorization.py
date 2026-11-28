from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.routes.verification import _active_reviewer, _apply_decision
from app.schemas.verification import VerificationDecisionCreate


def test_reviewer_without_active_grant_is_forbidden():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None
    with pytest.raises(HTTPException) as error:
        _active_reviewer(db, uuid4())
    assert error.value.status_code == 403


def test_active_proof_reviewer_grant_is_accepted():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = object()
    assert _active_reviewer(db, uuid4()) is None


def test_reviewer_cannot_review_own_claim():
    reviewer_id = uuid4()
    claim = SimpleNamespace(id=uuid4(), profile_id=uuid4())
    profile = SimpleNamespace(owner_id=reviewer_id)
    db = MagicMock()
    db.query.return_value.filter.return_value.first.side_effect = [claim, profile]

    with pytest.raises(HTTPException) as error:
        _apply_decision(
            db, reviewer_id, "claim", claim.id,
            VerificationDecisionCreate(decision="verified", rationale="Reviewed source and corroborating records."),
        )
    assert error.value.status_code == 403
    assert "own" in error.value.detail
    db.add.assert_not_called()
