"""Safe, versioned PostgreSQL migration runner for Atlas.

Run from services/api:
    python scripts/migrate.py
    python scripts/migrate.py --check
    python scripts/migrate.py --baseline-existing-schema  # existing DBs only
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psycopg

MIGRATIONS_DIR = Path(__file__).resolve().parents[1] / "migrations"
LEDGER = "public.atlas_schema_migrations"
LOCK_ID = 4_701_260_191_842_031
MIGRATION_NAME = re.compile(r"^(\d{4})_[a-z0-9][a-z0-9_]*\.sql$")


class MigrationError(RuntimeError):
    """Raised when migration history or execution is unsafe."""


@dataclass(frozen=True)
class Migration:
    version: int
    filename: str
    checksum: str
    sql: str


def load_migrations(directory: Path = MIGRATIONS_DIR) -> list[Migration]:
    if not directory.is_dir():
        raise MigrationError(f"Migration directory does not exist: {directory}")
    files = sorted(directory.iterdir(), key=lambda item: item.name)
    migrations: list[Migration] = []
    seen_versions: set[int] = set()

    for path in files:
        if path.is_dir():
            continue
        match = MIGRATION_NAME.fullmatch(path.name)
        if not match:
            raise MigrationError(
                f"Unexpected file in migrations directory: {path.name}. "
                "Use the format NNNN_description.sql."
            )
        version = int(match.group(1))
        if version in seen_versions:
            raise MigrationError(f"Duplicate migration version: {version:04d}")
        seen_versions.add(version)
        raw = path.read_bytes()
        if not raw.strip():
            raise MigrationError(f"Migration is empty: {path.name}")
        migrations.append(
            Migration(
                version=version,
                filename=path.name,
                checksum=hashlib.sha256(raw).hexdigest(),
                sql=raw.decode("utf-8"),
            )
        )

    if not migrations:
        raise MigrationError("No SQL migrations were found.")
    expected = list(range(1, len(migrations) + 1))
    actual = [item.version for item in migrations]
    if actual != expected:
        raise MigrationError(
            f"Migration versions must be contiguous from 0001; found {actual}."
        )
    return migrations


def _ledger_rows(conn: Any) -> list[tuple[int, str, str, str]]:
    with conn.cursor() as cursor:
        cursor.execute(
            f"SELECT migration_version, filename, checksum, execution_mode FROM {LEDGER} "
            "ORDER BY migration_version"
        )
        return cursor.fetchall()


def _validate_history(
    migrations: list[Migration], applied: list[tuple[int, str, str, str]]
) -> int:
    if len(applied) > len(migrations):
        raise MigrationError(
            "Database contains migration versions not present in this checkout."
        )
    for index, row in enumerate(applied):
        version, filename, checksum, execution_mode = row
        expected = migrations[index]
        if version != expected.version:
            raise MigrationError(
                "Applied migration history has a gap or out-of-order version."
            )
        if filename != expected.filename:
            raise MigrationError(
                f"Migration {version:04d} filename differs from the applied ledger."
            )
        if execution_mode not in {"applied", "baseline"}:
            raise MigrationError(f"Migration {version:04d} has an invalid execution mode.")
        if checksum != expected.checksum:
            raise MigrationError(
                f"Checksum mismatch for migration {version:04d} ({filename}); "
                "do not edit an applied migration. Add a new migration instead."
            )
    return len(applied)


def run_migrations(
    conn: Any,
    migrations: list[Migration],
    *,
    check_only: bool = False,
    baseline_existing_schema: bool = False,
) -> list[str]:
    """Apply or inspect migrations while the caller holds the advisory lock."""
    if check_only:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT to_regclass(%s)",
                ("public.atlas_schema_migrations",),
            )
            exists = cursor.fetchone()[0] is not None
        applied = _ledger_rows(conn) if exists else []
        applied_count = _validate_history(migrations, applied)
        return [
            f"{item.version:04d} {item.filename}: "
            + (applied[index][3] if index < applied_count else "pending")
            for index, item in enumerate(migrations)
        ]

    with conn.transaction():
        with conn.cursor() as cursor:
            cursor.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {LEDGER} (
                    migration_version INTEGER PRIMARY KEY CHECK (migration_version > 0),
                    filename TEXT NOT NULL UNIQUE,
                    checksum CHAR(64) NOT NULL,
                    execution_mode TEXT NOT NULL CHECK (execution_mode IN ('applied', 'baseline')),
                    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
                """
            )

    applied = _ledger_rows(conn)
    applied_count = _validate_history(migrations, applied)

    if baseline_existing_schema:
        if applied_count:
            raise MigrationError(
                "Baseline mode is only allowed when the migration ledger is empty."
            )
        with conn.transaction():
            with conn.cursor() as cursor:
                for item in migrations:
                    cursor.execute(
                        f"INSERT INTO {LEDGER} "
                        "(migration_version, filename, checksum, execution_mode) VALUES (%s, %s, %s, 'baseline')",
                        (item.version, item.filename, item.checksum),
                    )
        return [
            f"{item.version:04d} {item.filename}: recorded as baseline"
            for item in migrations
        ]

    applied_names: list[str] = []
    for item in migrations[applied_count:]:
        # Each migration and its ledger row commit atomically. Separate
        # transactions are essential for enum additions used by later files.
        with conn.transaction():
            with conn.cursor() as cursor:
                cursor.execute(item.sql)
                cursor.execute(
                    f"INSERT INTO {LEDGER} "
                    "(migration_version, filename, checksum, execution_mode) VALUES (%s, %s, %s, 'applied')",
                    (item.version, item.filename, item.checksum),
                )
        applied_names.append(
            f"{item.version:04d} {item.filename}: applied"
        )
    return applied_names


def database_dsn() -> str:
    value = os.environ.get("DATABASE_URL", "").strip()
    if not value:
        raise MigrationError("DATABASE_URL is required; no database URL was found.")
    if value.startswith("postgresql+psycopg://"):
        value = "postgresql://" + value.removeprefix("postgresql+psycopg://")
    if not value.startswith(("postgresql://", "postgres://")):
        raise MigrationError("DATABASE_URL must be a PostgreSQL connection URL.")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Apply Atlas PostgreSQL migrations.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Report applied/pending migrations without changing the database.",
    )
    parser.add_argument(
        "--baseline-existing-schema",
        action="store_true",
        help=(
            "Record all current migration checksums without executing SQL. "
            "For an existing database only, after an operator has independently "
            "verified that every migration's effects are already present."
        ),
    )
    args = parser.parse_args(argv)
    if args.check and args.baseline_existing_schema:
        parser.error("--check and --baseline-existing-schema cannot be combined.")

    try:
        migrations = load_migrations()
        with psycopg.connect(database_dsn(), autocommit=True) as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_lock(%s)", (LOCK_ID,))
            try:
                output = run_migrations(
                    conn,
                    migrations,
                    check_only=args.check,
                    baseline_existing_schema=args.baseline_existing_schema,
                )
            finally:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT pg_advisory_unlock(%s)", (LOCK_ID,))
        for line in output:
            print(line)
        if args.check and any(line.endswith(": pending") for line in output):
            return 1
        if not output:
            print("Atlas database schema is up to date.")
        return 0
    except (MigrationError, psycopg.Error, OSError, UnicodeError) as exc:
        print(f"Migration error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
