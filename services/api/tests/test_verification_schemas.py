import pytest
from pydantic import ValidationError

from app.schemas.verification import VerificationDecisionCreate


def test_verification_decision_requires_a_supported_decision_and_reason():
    payload = VerificationDecisionCreate(decision="verified", rationale="Reviewed source and corroborating records.")
    assert payload.rationale.startswith("Reviewed")
    for decision in ("unknown", "approved"):
        with pytest.raises(ValidationError):
            VerificationDecisionCreate(decision=decision, rationale="A sufficiently detailed rationale")
    with pytest.raises(ValidationError):
        VerificationDecisionCreate(decision="rejected", rationale="short")


def test_verification_rationale_is_trimmed_and_minimum_applies_after_trim():
    payload = VerificationDecisionCreate(decision="needs_changes", rationale="  Please provide the original artifact.  ")
    assert payload.rationale == "Please provide the original artifact."
    with pytest.raises(ValidationError):
        VerificationDecisionCreate(decision="rejected", rationale="          ")
