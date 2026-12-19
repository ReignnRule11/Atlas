# Staging database migration procedure

This repository does not provision a staging database or deploy the API. This workflow is an operator-controlled migration gate for a separately provisioned staging PostgreSQL instance; it is not a database backup system or an application deployment pipeline.

## One-time GitHub configuration

1. Provision a dedicated PostgreSQL staging database with network access restricted to the required application and GitHub Actions runner path. Do not reuse production or local development credentials.
2. In **Settings → Environments**, create an environment named `staging`. Configure required reviewers and prevent self-review where the repository's GitHub plan/settings support it. The workflow references this environment, but repository code cannot enforce reviewer protection if the environment is left unprotected.
3. Add these environment-scoped secrets to `staging`:
   - `STAGING_DATABASE_URL`: PostgreSQL URL for the staging database, with least-privilege migration permissions.
   - `STAGING_API_HEALTH_URL`: HTTPS base URL of the deployed staging API (without a trailing `/ready` path).
4. Configure the staging database provider's native automated backups and retention. Before each migration run, create or confirm a fresh provider-native backup/snapshot and ensure the restore point is identifiable. Test restore procedures separately; a backup existing is not proof that it is restorable.
5. Ensure the staging API is deployed against this same database before running the migration workflow. The final `/ready` check verifies API/database readiness after the schema change.

## Operator runbook

1. Open **Actions → Staging database migrations → Run workflow** and select the `main` branch.
2. Confirm the provider-native backup/snapshot is complete. Set `backup_confirmed` to true and provide its non-secret identifier in `backup_reference`. Never enter a password, connection URL, token, or other credential in this field.
3. Obtain the configured GitHub Environment approval.
4. Review the run output. The workflow checks that the target URL and HTTPS readiness URL are configured, inspects migration history, applies the versioned runner, checks that no migration remains pending, and calls the staging API `/ready` endpoint.
5. If any step fails, stop. Do not rerun blindly or use baseline mode to bypass a migration error. Inspect the database and workflow logs, preserve the backup, and prepare a forward corrective migration if needed.

## Safety properties and boundaries

- Manual dispatch only; the job runs only when dispatched from `main` and has a 15-minute job timeout.
- The `staging` GitHub Environment scopes the database and API URL secrets and can require human approval. Secrets are injected only into the specific preflight, migration, and readiness steps that need them; checkout and dependency-install steps do not receive database credentials.
- A backup attestation and non-secret backup reference are mandatory. The reference format is validated but its value is deliberately withheld from workflow logs and the job summary. The workflow does not create, validate, or restore backups; these remain provider/operator responsibilities.
- The migration runner's advisory lock, migration ledger, checksum validation, and per-migration transactions remain authoritative.
- The workflow does not use `--baseline-existing-schema`, modify production, provision infrastructure, deploy application code, or expose the database URL in logs.
- GitHub-hosted runner network access must be allowed by the staging database's network policy. If the database cannot safely accept GitHub-hosted runner connections, use a controlled self-hosted runner inside the staging network after a separate security review.
- The final readiness check is a narrow smoke test, not a complete staging acceptance, security, backup-restore, or disaster-recovery test.
- A successful workflow run is evidence that this migration procedure completed against the configured staging target. It is not evidence of production readiness.

## Required operator evidence before production planning

- Staging provider and database identity confirmed.
- Backup and restore test completed and recorded.
- Migration workflow completed successfully against staging.
- API readiness and representative authenticated workflows tested.
- Security, privacy, monitoring, access-control, and incident-response reviews completed.
