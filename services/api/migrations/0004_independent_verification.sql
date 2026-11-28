-- Add a distinct claimant-actionable state before creating verification tables.
-- Apply after 0003_audit_events.sql and commit this migration before 0005.
ALTER TYPE evidence_status ADD VALUE IF NOT EXISTS 'needs_changes';
ALTER TYPE claim_status ADD VALUE IF NOT EXISTS 'needs_changes';
