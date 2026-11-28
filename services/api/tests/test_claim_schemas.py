import pytest
from pydantic import ValidationError

from app.schemas.claims import ClaimCreate


def test_claim_statement_is_trimmed():
    payload = ClaimCreate(statement="  I built a production API  ")
    assert payload.statement == "I built a production API"


def test_claim_statement_rejects_blank_text():
    with pytest.raises(ValidationError):
        ClaimCreate(statement="   ")
