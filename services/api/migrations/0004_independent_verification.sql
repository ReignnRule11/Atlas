-- Independent Proof verification. Apply after 0003_audit_events.sql.
-- Reviewer grants are provisioned/revoked by trusted database operators only.\nALTER TYPE evidence_status ADD VALUE IF NOT EXISTS 'needs_changes';\nALTER TYPE claim_status ADD VALUE IF NOT EXISTS 'needs_changes';
CREATE TABLE reviewer_grants (
    id UUID PRIMARY KEY,
    reviewer_owner_id UUID NOT NULL REFERENCES owners(id) ON DELETE RESTRICT,
    granted_by_owner_id UUID NOT NULL REFERENCES owners(id) ON DELETE RESTRICT,
    scope VARCHAR(30) NOT NULL DEFAULT 'proof' CHECK (scope = 'proof'),
    granted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at TIMESTAMPTZ,
    CONSTRAINT ck_reviewer_grant_independent_grantor CHECK (reviewer_owner_id <> granted_by_owner_id)
);
CREATE INDEX ix_reviewer_grants_active ON reviewer_grants(reviewer_owner_id, revoked_at);

CREATE TABLE verification_decisions (
    id UUID PRIMARY KEY,
    reviewer_owner_id UUID NOT NULL REFERENCES owners(id) ON DELETE RESTRICT,
    claim_id UUID REFERENCES claims(id) ON DELETE RESTRICT,
    evidence_id UUID REFERENCES evidence_items(id) ON DELETE RESTRICT,
    decision VARCHAR(20) NOT NULL CHECK (decision IN ('verified', 'rejected', 'needs_changes', 'revoked')),
    rationale TEXT NOT NULL CHECK (length(rationale) >= 10),
    decided_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_verification_decision_single_target CHECK (
        (claim_id IS NOT NULL AND evidence_id IS NULL) OR
        (claim_id IS NULL AND evidence_id IS NOT NULL)
    )
);
CREATE INDEX ix_verification_decisions_claim ON verification_decisions(claim_id, decided_at);
CREATE INDEX ix_verification_decisions_evidence ON verification_decisions(evidence_id, decided_at);

-- Decision history is immutable to application roles; corrections are new decisions.
CREATE FUNCTION reject_verification_decision_mutation() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'verification_decisions is append-only';
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER verification_decisions_no_update
    BEFORE UPDATE OR DELETE ON verification_decisions
    FOR EACH ROW EXECUTE FUNCTION reject_verification_decision_mutation();
