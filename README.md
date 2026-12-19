# Atlas

**Professional Economy Infrastructure**

> Turn professional capability into economic opportunity.

Atlas is an evidence-centered professional platform in development. It is designed to connect professional identity, demonstrated work, opportunities, collaboration, learning, and economic activity while making the origin and verification status of professional claims explicit.

**Repository:** https://github.com/ReignnRule11/Atlas  
**Current delivery stage:** Identity and Proof foundation / API  
**Status:** Active development — not production-ready.

## Contents

- [Product thesis](#product-thesis)
- [Principles](#principles)
- [Product areas and roadmap](#product-areas-and-roadmap)
- [MVP scope](#mvp-scope)
- [Proof Graph](#proof-graph)
- [Current implementation](#current-implementation)
- [API reference](#api-reference)
- [Architecture](#architecture)
- [Repository structure](#repository-structure)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [Database migrations](#database-migrations)
- [Staging migration workflow](#staging-migration-workflow)
- [Testing and CI](#testing-and-ci)
- [Security and privacy](#security-and-privacy)
- [Known limitations](#known-limitations)
- [Contribution and documentation policy](#contribution-and-documentation-policy)

## Product thesis

Professional value should be **demonstrable, discoverable, and economically actionable**.

Professional identity and proof of capability are fragmented across resumes, portfolios, source repositories, project tools, job boards, and marketplaces. Atlas aims to connect these records into a user-controlled professional identity where claims can be linked to relevant evidence and their verification state is visible.

Atlas is not intended to be a social-feed-first professional network or a LinkedIn clone. The initial priority is a trustworthy identity and proof foundation. Discovery, matching, collaboration, and financial workflows should build on that foundation rather than precede it.

## Principles

1. **Evidence over unsupported claims.** A user-submitted statement is not equivalent to independently verified evidence.
2. **Explainable reputation.** No opaque AI reputation score. Any future signal must disclose its inputs, scope, limitations, and contestability.
3. **User control and privacy.** Private by default; visibility and evidence-sharing must be explicit.
4. **Honest provenance.** Preserve who supplied information and what process, if any, verified it.
5. **Utility before scale.** Validate repeated user value before expanding the product surface.
6. **Modular delivery.** Start with a modular monolith; extract services only when operational evidence justifies it.
7. **No simulated capability.** A roadmap item, schema, or UI shell must not be described as a working integration or shipped workflow.

## Product areas and roadmap

| Area | Intended capability | Current status |
|---|---|---|
| Identity | Professional profile, skills, experience, goals, availability | Partial API foundation |
| Proof | Projects, evidence, claims, relationships, verification states | Core owner-scoped API foundation |
| Opportunity | Jobs, gigs, grants, partnerships, collaborations | Planned |
| Intelligence | Grounded profile analysis, skill insights, explainable matching | Planned |
| Work | Teams, workspaces, milestones, collaboration, contribution records | Planned |
| Economy | Contracts, invoices, payments, revenue sharing, partner rails | Planned |
| Learning | Learning paths tied to demonstrated skills and outcomes | Planned |
| Network | Mentors, referrals, purposeful professional connections | Planned |

Roadmap sequence is subject to product validation, risk, and user evidence.

## MVP scope

The initial audience is builders, engineers, designers, product professionals, founders, and independent professionals.

The first product milestone is to let a professional authenticate through a configured identity provider, establish an Atlas owner identity and profile, record skills and experience, create projects and attach evidence links, express claims connected to skills/projects/evidence, distinguish self-reported information from independently verified information, and retain control over visibility.

The backend implements important pieces of this foundation. It does **not** yet deliver a complete end-user onboarding or public professional profile experience.

## Proof Graph

The Proof Graph connects a professional claim to records that may support or contextualize it.

### Current entities

- **Claim:** A statement associated with a professional profile. New claims are self-reported and private.
- **Evidence item:** An owner-submitted record attached to a project. It can include a URL, but the URL is not fetched or independently validated by the current API.
- **Skill:** A skill record attached to a profile. User-created skills are marked self-reported.
- **Project:** A project record owned through a professional profile.
- **Relationship:** An explicit typed edge between a claim and an evidence item, skill, or project.

### Relationship vocabulary

| Target | Supported relationship types |
|---|---|
| Evidence | supports, demonstrates |
| Skill | supports, demonstrates |
| Project | associated_with, contributes_to |

These are user-declared associations. They do not establish authorship, contribution, quality, impact, proficiency, or independent verification.

### Trust states

The data model includes self_reported, pending_review, needs_changes, verified, and rejected states. Owner-facing APIs assign self-reported/private defaults; claimants can submit their own claims and evidence for independent review but cannot set verification status or reviewer identity.

## Current implementation

This section describes code present in the repository, not the full product vision.

### Implemented backend capabilities

- FastAPI application with liveness and database-readiness endpoints.
- Provider-neutral OIDC access-token verification using RS256, configured issuer, audience, and JWKS URL.
- Verified issuer/subject mapped to an Atlas owner record; owner creation handles uniqueness races.
- Authenticated identity and owner lookup endpoints.
- Owner-scoped professional profile read/create/update.
- Owner-scoped skills list/create/delete.
- Owner-scoped experience list/create/update/delete.
- Owner-scoped projects list/create/update/delete.
- Owner-scoped evidence list/create/delete under a project.
- Owner-scoped claims list/create/update/delete.
- Owner-scoped, read-only audit history with bounded offset pagination and stable newest-first ordering.
- Independent claim/evidence review submissions, reviewer-gated decisions, claimant-visible decision history, and transactional audit events.
- Claim relationships to evidence, skills, and projects, with target ownership checks and target-specific relationship validation.
- Private-by-default profile, project, evidence, and claim creation behavior.
- SQL schema migrations for Identity/Proof, Proof Graph, append-only audit events, and independent verification.
- Transactional audit events for project, evidence, claim, and claim-relationship create/update/delete operations.
- Backend and web GitHub Actions workflows.

### Web application

The repository contains a Next.js application shell and starter dashboard. Backend APIs are ahead of the user-facing product experience. Not every API capability has a corresponding complete web workflow.

### Not implemented yet

- Atlas-managed passwords, registration credentials, refresh-token/session issuance, or account recovery. Authentication is delegated to an external OIDC provider.
- A configured production identity provider or production issuer/audience/JWKS values.
- Complete user-facing onboarding and polished profile, skills, projects, evidence, and claims workflows.
- Public profile and public Proof Graph read endpoints.
- Appeals workflow and reviewer self-service onboarding; reviewer grants are provisioned by trusted database operators.
- Audit export is not yet implemented; audit history is available only through the authenticated owner-scoped API.
- External repository or URL ingestion, authorship verification, or automated evidence checking.
- Opportunity ingestion, search, ranking, or matching.
- AI agents or AI-generated professional assessments.
- Teams, collaboration, contracts, invoicing, payment processing, or escrow.
- Production deployment configuration, operational monitoring, backups, restore procedures, and a completed security review.

## API reference

All domain routes below require a valid Bearer access token from a configured OIDC provider, except health/readiness and documentation endpoints.

### Health and documentation

| Method | Route | Purpose | Authentication |
|---|---|---|---|
| GET | /health | API liveness | No |
| GET | /ready | Database readiness check | No |
| GET | /docs | Swagger UI | No |
| GET | /openapi.json | OpenAPI schema | No |

### Authentication and owner mapping

| Method | Route | Purpose |
|---|---|---|
| GET | /auth/me | Return verified OIDC issuer and subject |
| GET | /auth/owner | Resolve or create the Atlas owner mapped to that identity |

Atlas maps the verified issuer and subject—not a client-supplied owner ID—to its internal owner record. Email-based account linking is not implemented.

### Professional profile

| Method | Route | Purpose |
|---|---|---|
| GET | /profiles/me | Read authenticated owner's profile |
| POST | /profiles/me | Create authenticated owner's profile |
| PATCH | /profiles/me | Update authenticated owner's profile |

Profile creation defaults to private visibility. A profile must exist before related skills, experience, projects, evidence, or claims can be managed.

### Skills and experience

| Method | Route | Purpose |
|---|---|---|
| GET | /profiles/me/skills | List skills |
| POST | /profiles/me/skills | Add a self-reported skill |
| DELETE | /profiles/me/skills/{skill_id} | Delete an owned skill |
| GET | /profiles/me/experiences | List experience records |
| POST | /profiles/me/experiences | Add an experience record |
| PATCH | /profiles/me/experiences/{experience_id} | Update an owned experience |
| DELETE | /profiles/me/experiences/{experience_id} | Delete an owned experience |

### Projects and evidence

| Method | Route | Purpose |
|---|---|---|
| GET | /profiles/me/projects | List owned projects |
| POST | /profiles/me/projects | Create a private project |
| PATCH | /profiles/me/projects/{project_id} | Update an owned project |
| DELETE | /profiles/me/projects/{project_id} | Delete an owned project |
| GET | /profiles/me/projects/{project_id}/evidence | List evidence for an owned project |
| POST | /profiles/me/projects/{project_id}/evidence | Add self-reported evidence |
| DELETE | /profiles/me/projects/{project_id}/evidence/{evidence_id} | Delete evidence from an owned project |

Evidence URLs are stored as submitted after basic HTTP/HTTPS scheme validation. The API does not fetch those URLs, verify their content, or establish who controls the linked resource.

### Proof verification

| Method | Route | Purpose |
|---|---|---|
| POST | /profiles/me/claims/{claim_id}/submit-for-review | Submit an owned claim for independent review |
| POST | /profiles/me/projects/{project_id}/evidence/{evidence_id}/submit-for-review | Submit owned evidence for independent review |
| POST | /review/claims/{claim_id}/decisions | Record an authorized review decision |
| POST | /review/evidence/{evidence_id}/decisions | Record an authorized evidence decision |
| GET | /profiles/me/verification-decisions?target_type=claim&target_id={id} | Read decision history for an owned claim or evidence item |

Reviewers require an active `proof` grant provisioned directly by a trusted database operator; there is no public or self-service grant endpoint. Reviewers cannot review their own profile's claims or evidence. Decisions require a rationale, are stored as append-only records, and are included in the audit trail. Claim/evidence deletion is restricted once decision history exists, and deleting a project is blocked when it would cascade-delete reviewed evidence, so immutable records cannot be silently cascaded away. `needs_changes` sets a distinct `needs_changes` state that the claimant can revise and resubmit; `revoked` returns a previously verified item to `pending_review`. A revoked decision is allowed only for a currently verified item. This workflow records reviewer assessment; it does not automatically fetch or authenticate external evidence URLs.

### Audit history

| Method | Route | Purpose |
|---|---|---|
| GET | /profiles/me/audit-events | List audit events attributed to the authenticated owner |

The endpoint accepts `limit` (default 50, range 1–100) and `offset` (default 0, range 0–10,000). Results are ordered newest-first by `occurred_at` and then event UUID for stable pagination. The actor filter is derived from the verified owner dependency; clients cannot request another owner's history. The response omits the actor UUID and exposes only event identifiers, event/entity types, entity ID, minimal operation metadata, and timestamp. No write endpoints or audit export are provided.

### Claims and Proof Graph

| Method | Route | Purpose |
|---|---|---|
| GET | /profiles/me/claims | List owned claims |
| POST | /profiles/me/claims | Create a private, self-reported claim |
| PATCH | /profiles/me/claims/{claim_id} | Update an owned claim |
| DELETE | /profiles/me/claims/{claim_id} | Delete an owned claim |
| GET | /profiles/me/claims/{claim_id}/links | List a claim's relationships |
| POST | /profiles/me/claims/{claim_id}/links | Link owned evidence, skill, or project |
| DELETE | /profiles/me/claims/{claim_id}/links/{target_type}/{target_id} | Remove a claim relationship |

Claim and target ownership are checked against the authenticated owner's profile. Missing or foreign-owned records are not exposed through these routes. Duplicate graph edges return a conflict response.

For authoritative request and response schemas, use the running API's OpenAPI document at /openapi.json.

## Architecture

Atlas is currently a modular monolith.

| Layer | Technology |
|---|---|
| Web | Next.js 15.5, React 19, TypeScript |
| API | FastAPI, Python 3.12 |
| Data access | SQLAlchemy 2.x |
| Database | PostgreSQL 16 |
| Authentication | OIDC access-token verification, PyJWT/JWKS, RS256 |
| API tests | pytest, FastAPI TestClient / HTTPX |
| Local orchestration | Docker Compose |
| CI | GitHub Actions |

The API is separated into core configuration/authentication, domain models, database access, schemas, and route modules. Persistence uses PostgreSQL UUID identifiers, foreign keys, constraints, and indexes.

## Repository structure

~~~text
Atlas/
├── .github/
│   └── workflows/
│       ├── api.yml
│       └── web.yml
├── apps/
│   └── web/
│       ├── app/
│       ├── Dockerfile
│       ├── next.config.ts
│       ├── package.json
│       └── tsconfig.json
├── services/
│   └── api/
│       ├── app/
│       │   ├── core/          # Configuration, OIDC auth, owner mapping
│       │   ├── db/            # SQLAlchemy base and session
│       │   ├── domain/        # Persistent domain models
│       │   ├── routes/        # HTTP route modules
│       │   ├── schemas/       # Pydantic request/response schemas
│       │   └── main.py
│       ├── migrations/        # Ordered PostgreSQL SQL migrations
│       ├── scripts/           # Explicit versioned migration runner
│       ├── tests/
│       ├── Dockerfile
│       ├── pytest.ini
│       └── requirements.txt
├── .env.example
├── docker-compose.yml
└── README.md
~~~

This tree is representative; consult the repository for the complete file list.

## Getting started

### Prerequisites

- Git
- Docker Engine and Docker Compose plugin (recommended)
- Or, for individual services: Python 3.12+, Node.js 22+, npm, and PostgreSQL 16

### 1. Clone

~~~bash
git clone https://github.com/ReignnRule11/Atlas.git
cd Atlas
~~~

### 2. Configure local environment

~~~bash
cp .env.example .env
~~~

Sample database credentials are for local development only. Never commit a real .env file or use sample credentials in a deployed environment.

### 3. Start the local stack

~~~bash
docker compose up --build
~~~

Expected local endpoints:

- Web: http://localhost:3000
- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- Liveness: http://localhost:8000/health
- Readiness: http://localhost:8000/ready

Stop the stack:

~~~bash
docker compose down
~~~

The named PostgreSQL volume persists local data. The command docker compose down -v deletes that volume and is destructive.

### Run the web app independently

~~~bash
cd apps/web
npm install
npm run dev
~~~

Checks:

~~~bash
npm run typecheck
npm run build
~~~

### Run the API independently

~~~bash
cd services/api
python -m venv .venv
# Activate .venv for your operating system
pip install -r requirements.txt
pytest -q
uvicorn app.main:app --reload
~~~

The API's /ready endpoint requires a reachable PostgreSQL database. Configure DATABASE_URL for the environment in which the API process runs.

## Configuration

| Variable | Required for | Description |
|---|---|---|
| DATABASE_URL | API/database | SQLAlchemy PostgreSQL connection URL |
| API_CORS_ORIGINS | Browser integration | Comma-separated allowed origins |
| OIDC_ISSUER | Authenticated API routes | Exact expected token issuer |
| OIDC_AUDIENCE | Authenticated API routes | Expected access-token audience |
| OIDC_JWKS_URL | Authenticated API routes | Provider's JSON Web Key Set endpoint |

Example local database URL:

~~~text
postgresql+psycopg://atlas:atlas@localhost:5432/atlas
~~~

Inside the Docker Compose network, the database hostname is db:

~~~text
postgresql+psycopg://atlas:atlas@db:5432/atlas
~~~

All three OIDC settings must be configured for protected endpoints to authenticate successfully. The verifier currently accepts RS256-signed tokens and validates issuer, audience, and required time/identity claims. Atlas does not issue access tokens or manage provider credentials.

## Database migrations

SQL migrations are stored in `services/api/migrations` and are ordered numerically. The versioned runner at `services/api/scripts/migrate.py` records each applied migration in `public.atlas_schema_migrations` with its filename, SHA-256 checksum, execution mode (`applied` or operator-recorded `baseline`), and timestamp:

1. 0001_identity_proof.sql — owners, professional profiles, skills, experiences, projects, and evidence.
2. 0002_proof_graph.sql — claims and typed claim-to-evidence/skill/project relationship tables.
3. 0003_audit_events.sql — append-only audit records for project, evidence, claim, and claim-link mutations.
4. 0004_independent_verification.sql — adds the distinct needs_changes state to claim/evidence status enums.
5. 0005_independent_verification.sql — operator-provisioned reviewer grants and immutable claim/evidence verification decisions.

The owner-scoped audit history endpoint is read-only and does not change the migration schema.

### Run migrations

The runner uses a PostgreSQL session-level advisory lock so two deployers cannot apply migrations concurrently. It validates contiguous migration numbering, records SHA-256 checksums and whether each entry was executed or baselined, rejects changed or missing applied migrations, and applies each SQL file and its ledger row in one transaction. Each migration has its own transaction; this is required by the enum change in migration `0004`. A failed migration rolls back its SQL and does not receive a ledger entry. Re-running the command is safe and skips migrations already recorded with matching checksums.

After starting the local Compose stack, explicitly run:

~~~bash
docker compose exec api python scripts/migrate.py
~~~

Inspect status without changing the database:

~~~bash
docker compose exec api python scripts/migrate.py --check
~~~

For a local API process outside Compose, set `DATABASE_URL` in the process environment and run `python services/api/scripts/migrate.py` from the repository root. The runner accepts the repository's `postgresql+psycopg://` URL form and normalizes it for psycopg. The API container includes both the runner and SQL migration files.

**Existing databases:** If migrations were previously applied manually, do not run the normal command against that database before reconciling its schema history. After a database operator has independently verified that every migration from `0001` through the current latest migration was fully applied, the operator may run `docker compose exec api python scripts/migrate.py --baseline-existing-schema` once to record the matching filenames and checksums without re-executing SQL. Baseline mode does not inspect or prove that the schema matches; using it against a fresh, partially migrated, or uncertain database can permanently misrepresent migration history. Take and verify a backup first.

Migrations are never applied automatically at API startup or by `docker compose up`. There is no automatic downgrade mechanism; corrective schema changes must be delivered as new forward migrations. Back up important data before schema changes.


## Staging migration workflow

A manual, approval-gated GitHub Actions workflow is available for a separately provisioned staging database. It requires a provider-native backup attestation, uses the `staging` GitHub Environment, scopes database credentials to the exact preflight/migration steps that need them, withholds the backup identifier from logs, checks migration history before and after applying changes, and verifies the deployed staging API's `/ready` endpoint. The job has a 15-minute timeout. It does not provision a database, create or restore backups, deploy application code, or touch production.

See [the staging migration operator runbook](docs/staging-migrations.md) for required environment protection, secrets, network prerequisites, and the run procedure. Required reviewers must be configured in GitHub Environment settings; the workflow cannot make an unprotected environment require approval.

## Testing and CI

The repository defines two GitHub Actions workflows:

- **API checks:** starts a disposable PostgreSQL 16 service, installs API dependencies, runs pytest -q (including real-database migration application, idempotency, enum, and append-only audit-trigger integration checks), and compiles Python application and migration-runner sources.
- **Web checks:** installs web dependencies, runs the TypeScript type-check, and builds the production web bundle.

The workflows are path-filtered to their respective application directories and workflow files. A documentation-only change does not by itself exercise the API or web test suites.

Run relevant checks locally before opening a pull request. The live PostgreSQL integration test is enabled in CI through ATLAS_TEST_DATABASE_URL; local runs can set that variable to a fresh, disposable PostgreSQL database. The test refuses to run if the Atlas migration ledger already exists, and must never be pointed at a production or data-bearing database. A merged change, a successful CI run, and a production deployment are three different states; report each accurately.

## Security and privacy

Current safeguards include:

- Protected domain routes require a verified Bearer access token.
- Atlas owner identity is derived from verified issuer and subject claims.
- Domain records are scoped to the authenticated owner's profile.
- Profile, project, evidence, and claim creation defaults to private visibility.
- User-created skills, evidence, and claims are marked self-reported by the server.
- Claimants cannot set claim verification status, source, or visibility through claim creation/update schemas.
- Claim relationship targets are checked for ownership before linking.
- Duplicate owner identities and duplicate graph edges are constrained.

These safeguards are a foundation, not a completed security certification.

Audit events are inserted in the same database transaction as the corresponding mutation. The database migration installs a trigger that rejects UPDATE and DELETE on audit rows. Audit records retain the actor owner UUID without a foreign key so the record is not removed with an owner, and store operation metadata rather than claim text or evidence URLs. The `metadata` column uses PostgreSQL `JSONB`, matching the SQLAlchemy `AuditEvent` mapping. This is append-only at the database trigger layer, but not tamper-proof against a database superuser or table owner.

Before real users store sensitive information, Atlas still needs a reviewed authorization model, rate limiting and abuse controls, privacy/consent and data lifecycle workflows, security headers, a scoped audit-history read/export policy, verification governance, backup/restore testing, operational monitoring, dependency/container scanning, and a production deployment review.

Do not upload sensitive identity documents, confidential client materials, or private evidence to the current development system.

## Known limitations

- No production identity provider is configured by default.
- No public profile or public proof-discovery endpoints are exposed.
- External evidence URL ownership, content authenticity, and factual truth are not automatically established by the reviewer workflow.
- An evidence URL is only a user-submitted reference.
- Cascaded child-row deletions are represented by the parent deletion event rather than individual child events. Audit history is currently API-only; no web interface or export is provided.
- No appeals workflow or reviewer self-service onboarding is available. Reviewer authorization requires trusted operator provisioning.
- The web app is a starter shell and does not yet expose the complete backend feature set as finished user journeys.
- Migrations require an explicit operator command; API startup and Compose startup do not apply them. There is no automatic downgrade mechanism. Existing manually migrated databases require a carefully verified one-time baseline.
- No production deployment, service-level objective, backup guarantee, or disaster-recovery claim is made by this repository.

## Contribution and documentation policy

Atlas is developed through small, reviewable pull requests.

For each substantive change:

1. State the user problem and expected outcome.
2. Define acceptance criteria and security/privacy implications.
3. Implement tests alongside behavior changes.
4. Verify ownership boundaries and failure cases where relevant.
5. Report CI and deployment status accurately.
6. Update this README in the same pull request whenever routes, schemas, architecture, configuration, migrations, setup, security behavior, limitations, or roadmap status change.

**README maintenance is part of feature completion.** New endpoints must be added to the API reference; new environment variables and migrations must be documented; completed features must move from planned/not implemented to implemented only when the code supports that claim. Remove obsolete statements rather than allowing the document to drift.

Avoid placeholder integrations, simulated workflows presented as real, premature microservices, and claims of production readiness without evidence.

## License

No license has been selected yet. Unless a license is added to this repository, reuse and redistribution permissions are not granted by default.
