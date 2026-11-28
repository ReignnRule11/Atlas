import pytest
from pydantic import ValidationError

from app.schemas.claims import ClaimCreate, ClaimLinkCreate, ClaimUpdate


def test_claim_statement_is_trimmed_and_blank_is_rejected():
    assert ClaimCreate(statement="  Deliver measurable outcomes ").statement == "Deliver measurable outcomes"
    with pytest.raises(ValidationError):
        ClaimCreate(statement="   ")


def test_claim_update_rejects_null_or_blank_statement():
    with pytest.raises(ValidationError):
        ClaimUpdate(statement=None)
    with pytest.raises(ValidationError):
        ClaimUpdate(statement="  ")


def test_claim_link_accepts_explicit_supported_relationship():
    link = ClaimLinkCreate(target_type="evidence", target_id="a7f5a02c-4f3e-4a5d-9b2d-cbdf2e3f4d11", relationship_type="supports")
    assert link.target_type == "evidence"


def test_claim_link_rejects_unknown_target_or_relationship():
    with pytest.raises(ValidationError):
        ClaimLinkCreate(target_type="profile", target_id="a7f5a02c-4f3e-4a5d-9b2d-cbdf2e3f4d11", relationship_type="supports")
    with pytest.raises(ValidationError):
        ClaimLinkCreate(target_type="evidence", target_id="a7f5a02c-4f3e-4a5d-9b2d-cbdf2e3f4d11", relationship_type="owns")
