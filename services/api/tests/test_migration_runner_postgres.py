"""Real PostgreSQL integration coverage for the versioned migration runner.

The API CI job supplies a disposable PostgreSQL service. Local runs may set
ATLAS_TEST_DATABASE_URL to a disposable database; this suite never drops
existing application tables or schemas.
"""
from __future__ import annotations

import os
from uuid import uuid4

import psycopg
import pytest

from scripts.migrate import load_migrations, run_migrations


DATABASE_URL = os.getenv("ATLAS_TEST_DATABASE_URL")


@pytest.mark.skipif(not DATABASE_URL, reason="requires disposable PostgreSQL test database")
def test_all_migrations_apply_on_postgresql_and_enforce_database_guards():
    migrations = load_migrations()

    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        # CI provisions a fresh database for this job. Refuse to run against
        # a database that already has Atlas migration history.
        with conn.cursor() as cursor:
            cursor.execute("SELECT to_regclass('public.atlas_schema_migrations')")
            if cursor.fetchone()[0] is not None:
                pytest.fail("integration database is not fresh; refusing to mutate it")

        applied = run_migrations(conn, migrations)
        assert len(applied) == len(migrations)
        assert all(line.endswith(": applied") for line in applied)

        # A second run must be a no-op and the check must report executed
        # migration provenance without changing schema state.
        assert run_migrations(conn, migrations) == []
        status = run_migrations(conn, migrations, check_only=True)
        assert len(status) == len(migrations)
        assert all(line.endswith(": applied") for line in status)

        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT enumlabel FROM pg_enum "
                "JOIN pg_type ON pg_enum.enumtypid = pg_type.oid "
                "WHERE pg_type.typname IN ('claim_status', 'evidence_status')"
            )
            enum_values = {row[0] for row in cursor.fetchall()}
            assert "needs_changes" in enum_values

            event_id = uuid4()
            actor_id = uuid4()
            cursor.execute(
                "INSERT INTO audit_events "
                "(id, actor_owner_id, event_type, entity_type, entity_id, metadata) "
                "VALUES (%s, %s, 'integration.test', 'migration_test', %s, %s)",
                (event_id, actor_id, uuid4(), psycopg.types.json.Jsonb({"suite": "postgres"})),
            )

            with pytest.raises(psycopg.errors.RaiseException, match="append-only"):
                cursor.execute(
                    "UPDATE audit_events SET event_type = 'tampered' WHERE id = %s",
                    (event_id,),
                )
            with pytest.raises(psycopg.errors.RaiseException, match="append-only"):
                cursor.execute("DELETE FROM audit_events WHERE id = %s", (event_id,))
