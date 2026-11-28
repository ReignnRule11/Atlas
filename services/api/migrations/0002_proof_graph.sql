-- Atlas Proof Graph foundation.
-- Apply after 0001_identity_proof.sql.
CREATE TYPE claim_status AS ENUM ('self_reported', 'pending_review', 'verified', 'rejected');
CREATE TYPE claim_visibility AS ENUM ('private', 'unlisted', 'public');

CREATE TABLE claims (
    id UUID PRIMARY KEY,
    profile_id UUID NOT NULL REFERENCES professional_profiles(id) ON DELETE CASCADE,
    statement VARCHAR(500) NOT NULL CHECK (length(statement) > 0),
    description TEXT,
    source VARCHAR(30) NOT NULL DEFAULT 'self_reported' CHECK (source IN ('self_reported', 'imported')),
    verification_status claim_status NOT NULL DEFAULT 'self_reported',
    visibility claim_visibility NOT NULL DEFAULT 'private',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_claims_profile ON claims(profile_id);
CREATE INDEX ix_claims_status ON claims(verification_status);

CREATE TABLE claim_evidence_links (
    claim_id UUID NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
    evidence_id UUID NOT NULL REFERENCES evidence_items(id) ON DELETE CASCADE,
    relationship_type VARCHAR(30) NOT NULL DEFAULT 'supports' CHECK (relationship_type IN ('supports', 'demonstrates')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (claim_id, evidence_id)
);

CREATE TABLE claim_skill_links (
    claim_id UUID NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
    skill_id UUID NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    relationship_type VARCHAR(30) NOT NULL DEFAULT 'demonstrates' CHECK (relationship_type IN ('demonstrates', 'supports')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (claim_id, skill_id)
);

CREATE TABLE claim_project_links (
    claim_id UUID NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    relationship_type VARCHAR(30) NOT NULL DEFAULT 'associated_with' CHECK (relationship_type IN ('associated_with', 'contributes_to')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (claim_id, project_id)
);
