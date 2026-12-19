from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

import pytest

from scripts.migrate import (
    Migration,
    MigrationError,
    _validate_history,
    load_migrations,
    run_migrations,
)


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection
        self.result = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, statement, params=None):
        normalized = " ".join(statement.split())
        if normalized.startswith("SELECT to_regclass"):
            self.result = (
                "public.atlas_schema_migrations"
                if self.connection.ledger_exists
                else None,
            )
        elif normalized.startswith("CREATE TABLE IF NOT EXISTS public.atlas_schema_migrations"):
            self.connection.ledger_exists = True
        elif normalized.startswith("SELECT migration_version, filename, checksum"):
            self.result = [row[:4] for row in sorted(self.connection.rows, key=lambda row: row[0])]
        elif normalized.startswith("INSERT INTO public.atlas_schema_migrations"):
            mode = "baseline" if "'baseline'" in normalized else "applied"
            self.connection.rows.append(tuple(params) + (mode,))
        elif normalized.startswith("SELECT pg_advisory"):
            self.result = (True,)
        elif normalized.startswith("-- FAIL"):
            raise RuntimeError("simulated SQL failure")
        elif normalized.startswith("SELECT pg_advisory_unlock"):
            self.result = (True,)
        else:
            self.connection.executed.append(statement)

    def fetchall(self):
        return self.result or []

    def fetchone(self):
        return self.result


class FakeConnection:
    def __init__(self):
        self.ledger_exists = False
        self.rows = []
        self.executed = []

    def cursor(self):
        return FakeCursor(self)

    @contextmanager
    def transaction(self):
        before = (
            self.ledger_exists,
            list(self.rows),
            list(self.executed),
        )
        try:
            yield
        except Exception:
            self.ledger_exists, self.rows, self.executed = before
            raise


def write_migrations(directory: Path, *contents: str) -> None:
    directory.mkdir(exist_ok=True)
    for index, content in enumerate(contents, start=1):
        (directory / f"{index:04d}_step_{index}.sql").write_text(content)


def test_repository_migrations_are_contiguous():
    assert [item.version for item in load_migrations()] == [1, 2, 3, 4, 5]


def test_load_migrations_orders_and_hashes_files(tmp_path):
    write_migrations(tmp_path, "SELECT 1;", "SELECT 2;")
    result = load_migrations(tmp_path)
    assert [item.version for item in result] == [1, 2]
    assert result[0].checksum != result[1].checksum
    assert result[0].filename == "0001_step_1.sql"


def test_load_migrations_rejects_version_gaps(tmp_path):
    (tmp_path / "0001_first.sql").write_text("SELECT 1;")
    (tmp_path / "0003_third.sql").write_text("SELECT 3;")
    with pytest.raises(MigrationError, match="contiguous"):
        load_migrations(tmp_path)


def test_load_migrations_rejects_unexpected_files(tmp_path):
    (tmp_path / "notes.txt").write_text("not a migration")
    with pytest.raises(MigrationError, match="Unexpected file"):
        load_migrations(tmp_path)


def test_load_migrations_rejects_empty_sql(tmp_path):
    write_migrations(tmp_path, "  ")
    with pytest.raises(MigrationError, match="empty"):
        load_migrations(tmp_path)


def test_history_rejects_checksum_drift():
    migration = Migration(1, "0001_first.sql", "expected", "SELECT 1;")
    with pytest.raises(MigrationError, match="Checksum mismatch"):
        _validate_history([migration], [(1, migration.filename, "different", "applied")])


def test_runner_applies_in_order_and_is_idempotent(tmp_path):
    write_migrations(tmp_path, "SELECT 'first';", "SELECT 'second';")
    migrations = load_migrations(tmp_path)
    conn = FakeConnection()

    first = run_migrations(conn, migrations)
    second = run_migrations(conn, migrations)

    assert first == [
        "0001 0001_step_1.sql: applied",
        "0002 0002_step_2.sql: applied",
    ]
    assert second == []
    assert [row[0] for row in conn.rows] == [1, 2]
    assert [row[3] for row in conn.rows] == ["applied", "applied"]
    assert conn.executed == ["SELECT 'first';", "SELECT 'second';"]


def test_failed_migration_does_not_record_its_version(tmp_path):
    write_migrations(tmp_path, "SELECT 'first';", "-- FAIL simulated failure")
    migrations = load_migrations(tmp_path)
    conn = FakeConnection()

    with pytest.raises(RuntimeError, match="simulated SQL failure"):
        run_migrations(conn, migrations)

    assert [row[0] for row in conn.rows] == [1]
    assert conn.executed == ["SELECT 'first';"]


def test_check_mode_does_not_create_ledger_or_execute_sql(tmp_path):
    write_migrations(tmp_path, "SELECT 1;")
    conn = FakeConnection()

    output = run_migrations(conn, load_migrations(tmp_path), check_only=True)

    assert output == ["0001 0001_step_1.sql: pending"]
    assert conn.ledger_exists is False
    assert conn.executed == []


def test_baseline_requires_empty_ledger_and_does_not_execute_sql(tmp_path):
    write_migrations(tmp_path, "SELECT 1;")
    migrations = load_migrations(tmp_path)
    conn = FakeConnection()

    output = run_migrations(
        conn, migrations, baseline_existing_schema=True
    )

    assert output == ["0001 0001_step_1.sql: recorded as baseline"]
    assert len(conn.rows) == 1
    assert conn.rows[0][3] == "baseline"
    assert run_migrations(conn, migrations, check_only=True) == [
        "0001 0001_step_1.sql: baseline"
    ]
    assert conn.executed == []
    with pytest.raises(MigrationError, match="ledger is empty"):
        run_migrations(conn, migrations, baseline_existing_schema=True)
