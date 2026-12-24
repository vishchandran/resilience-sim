#!/usr/bin/env python3
"""Apply immutable, transactional PostgreSQL migrations."""

import argparse
import hashlib
import re
import subprocess
from pathlib import Path


PATTERN = re.compile(
    r"V([0-9]{3,})__([a-z0-9_]+)\.sql"
)


def load_migrations(directory):
    migrations = []
    versions = set()

    for path in sorted(directory.glob("*.sql")):
        match = PATTERN.fullmatch(path.name)

        if not match:
            raise ValueError(
                f"Invalid migration filename: {path.name}"
            )

        version = int(match.group(1))

        if version in versions:
            raise ValueError(
                f"Duplicate migration version: {version}"
            )

        versions.add(version)
        raw = path.read_bytes()
        sql = raw.decode("utf-8")

        if not sql.strip():
            raise ValueError(
                f"Empty migration: {path.name}"
            )

        if re.search(r"(?m)^\s*\\", sql):
            raise ValueError(
                f"psql metacommand prohibited: {path.name}"
            )

        migrations.append((
            version,
            path.name,
            hashlib.sha256(raw).hexdigest(),
            sql
        ))

    if not migrations:
        raise ValueError("No migrations found")

    return sorted(migrations)


def build_script(migrations):
    parts = [
        r"\set ON_ERROR_STOP on",
        """
SET search_path TO pg_catalog, public;

SELECT pg_advisory_lock(600601);

BEGIN;

CREATE SCHEMA IF NOT EXISTS migration_control;

REVOKE ALL ON SCHEMA migration_control FROM PUBLIC;

CREATE TABLE IF NOT EXISTS
migration_control.schema_migrations (
    version INTEGER PRIMARY KEY,
    filename TEXT NOT NULL UNIQUE,
    checksum VARCHAR(64) NOT NULL,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (checksum ~ '^[a-f0-9]{64}$')
);

COMMIT;
"""
    ]

    for version, filename, checksum, sql in migrations:
        parts.append(f"""
BEGIN;

DO $migration_check$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM migration_control.schema_migrations
        WHERE version = {version}
          AND (
              checksum <> '{checksum}'
              OR filename <> '{filename}'
          )
    ) THEN
        RAISE EXCEPTION
            'Historical migration mismatch: {filename}';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM migration_control.schema_migrations
        WHERE version = {version}
    ) AND EXISTS (
        SELECT 1
        FROM migration_control.schema_migrations
        WHERE version > {version}
    ) THEN
        RAISE EXCEPTION
            'Out-of-order migration: {filename}';
    END IF;
END
$migration_check$;

SELECT NOT EXISTS (
    SELECT 1
    FROM migration_control.schema_migrations
    WHERE version = {version}
) AS migration_required
\\gset

\\if :migration_required

SET LOCAL search_path TO public, pg_catalog;

{sql}

INSERT INTO migration_control.schema_migrations (
    version, filename, checksum
) VALUES (
    {version}, '{filename}', '{checksum}'
);

\\echo APPLIED: {filename}

\\else

\\echo SKIPPED: {filename}

\\endif

COMMIT;
""")

    parts.append(
        "SELECT pg_advisory_unlock(600601);"
    )

    return "\n".join(parts)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--directory",
        type=Path,
        required=True
    )

    parser.add_argument(
        "--container",
        required=True
    )

    parser.add_argument(
        "--database",
        required=True
    )

    parser.add_argument(
        "--role",
        required=True
    )

    args = parser.parse_args()

    migrations = load_migrations(args.directory)
    script = build_script(migrations)

    subprocess.run(
        [
            "docker", "exec", "-i",
            args.container,
            "psql",
            "-X",
            "-w",
            "--set=ON_ERROR_STOP=1",
            "--username", args.role,
            "--dbname", args.database
        ],
        input=script,
        text=True,
        check=True
    )


if __name__ == "__main__":
    main()
