-- Atlas append-only audit trail for Proof Graph and evidence mutations.
-- Apply after 0002_proof_graph.sql.
CREATE TABLE audit_events (
    id UUID PRIMARY KEY,
    actor_owner_id UUID NOT NULL,
    event_type VARCHAR(80) NOT NULL CHECK (length(event_type) > 0),
    entity_type VARCHAR(40) NOT NULL CHECK (length(entity_type) > 0),
    entity_id UUID NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ix_audit_events_actor_time
    ON audit_events (actor_owner_id, occurred_at DESC);
CREATE INDEX ix_audit_events_entity
    ON audit_events (entity_type, entity_id);

-- Reject mutation/deletion at the database layer. The application role must
-- not own the table or have privileges to disable triggers.
CREATE FUNCTION reject_audit_event_mutation() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_events is append-only';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER audit_events_no_update
    BEFORE UPDATE OR DELETE ON audit_events
    FOR EACH ROW EXECUTE FUNCTION reject_audit_event_mutation();
