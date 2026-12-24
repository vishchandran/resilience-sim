#!/usr/bin/env python3
"""WBS-006.01 isolated PostgreSQL schema acceptance."""

import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

SERVICES = {
    "ledger": 6,
    "gmt": 5,
    "wire": 6,
    "compliance": 4,
    "fraud-risk": 5,
    "fx-pricing": 5,
    "reconciliation": 5,
    "gmt-network": 4,
    "wire-network": 6
}

IMAGE = os.environ["POSTGRES_VALIDATION_IMAGE"]
SUFFIX = secrets.token_hex(5)
CONTAINER = f"wbs00601-db-{SUFFIX}"
VOLUME = f"wbs00601-data-{SUFFIX}"

CHECKS = []
CLEANUP_ERRORS = []


def run(args, data=None, check=True):
    result = subprocess.run(
        args,
        input=data,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    if check and result.returncode:
        raise RuntimeError(
            f"Command failed: {args[0]} {args[1]}\n"
            f"{result.stdout}\n{result.stderr}"
        )

    return result


def record(name):
    CHECKS.append(name)
    print(f"PASS: {name}", flush=True)


def sql(database, role, statement, check=True):
    return run([
        "docker", "exec", "-i", CONTAINER,
        "psql", "-X", "-w", "-qAt",
        "--set=ON_ERROR_STOP=1",
        "--username", role,
        "--dbname", database
    ], statement, check=check)


def value(database, role, statement):
    return sql(database, role, statement).stdout.strip()


def denied(database, role, statement, expected):
    result = sql(
        database, role, statement, check=False
    )

    assert result.returncode != 0, (
        "Unexpected authorization", database, role
    )

    assert expected in result.stderr.lower(), (
        "Unexpected rejection reason", result.stderr
    )


def migrate(directory, database, role, check=True):
    return run([
        sys.executable,
        str(ROOT / "scripts/engineering/postgresql/apply-migrations.py"),
        "--directory", str(directory),
        "--container", CONTAINER,
        "--database", database,
        "--role", role
    ], check=check)


def validate_service(service, expected_tables):
    database = service.replace("-", "_")
    owner = database + "_migration"
    app = database + "_app"

    directory = (
        ROOT / "services" / service / "infrastructure"
    )

    sql("postgres", "postgres", f"""
        CREATE ROLE {owner} LOGIN
            NOSUPERUSER NOCREATEDB NOCREATEROLE
            NOREPLICATION NOBYPASSRLS;

        CREATE ROLE {app} LOGIN
            NOSUPERUSER NOCREATEDB NOCREATEROLE
            NOREPLICATION NOBYPASSRLS;

        CREATE DATABASE {database} OWNER {owner};

        REVOKE ALL ON DATABASE {database} FROM PUBLIC;

        GRANT CONNECT ON DATABASE {database}
            TO {owner}, {app};
    """)

    record(f"{service}: dedicated database and roles")

    first = migrate(
        directory / "migrations", database, owner
    )

    migrations = sorted(
        (directory / "migrations").glob("V*.sql")
    )

    assert migrations

    for migration in migrations:
        assert f"APPLIED: {migration.name}" in first.stdout

    count = value(database, owner, """
        SELECT count(*)
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_type = 'BASE TABLE';
    """)

    assert int(count) == expected_tables, (
        service, count, expected_tables
    )

    record(f"{service}: {expected_tables} business tables")

    second = migrate(
        directory / "migrations", database, owner
    )

    for migration in migrations:
        assert f"SKIPPED: {migration.name}" in second.stdout

    assert value(database, owner, """
        SELECT count(*)
        FROM migration_control.schema_migrations;
    """) == str(len(migrations))

    record(f"{service}: repeat migration is idempotent")

    sql(
        database, owner,
        (directory / "permissions.sql").read_text()
    )

    record(f"{service}: permission policy applied")

    tables = value(database, owner, """
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'public'
        ORDER BY tablename;
    """).splitlines()

    for table in tables:
        assert value(database, app, f"""
            SELECT has_table_privilege(
                current_user, 'public.{table}', 'SELECT'
            );
        """) == "t"

        assert value(database, app, f"""
            SELECT has_table_privilege(
                current_user, 'public.{table}', 'DELETE'
            );
        """) == "f"

        assert value(database, app, f"""
            SELECT has_table_privilege(
                current_user, 'public.{table}', 'TRUNCATE'
            );
        """) == "f"

    record(f"{service}: read access and destructive grants checked")

    denied(
        database, app,
        "CREATE TABLE unauthorized_table(id integer);",
        "permission denied"
    )

    record(f"{service}: application DDL denied")

    denied(
        database, app,
        "SELECT * FROM migration_control.schema_migrations;",
        "permission denied"
    )

    record(f"{service}: migration metadata access denied")

    denied(
        database, app,
        "UPDATE public.outbox_events SET payload = '{}'::jsonb;",
        "permission denied"
    )

    record(f"{service}: outbox payload modification denied")

    sql(database, app, """
        UPDATE public.outbox_events
        SET published_at = now(), attempt_count = 1
        WHERE false;
    """)

    record(f"{service}: outbox status update permitted")

    policy = (directory / "permissions.sql").read_text()

    append_only = re.findall(
        r"GRANT SELECT, INSERT ON public\.([a-z_]+)",
        policy
    )

    for table in append_only:
        if table == "outbox_events":
            continue

        assert value(database, app, f"""
            SELECT has_table_privilege(
                current_user, 'public.{table}', 'UPDATE'
            );
        """) == "f"

    record(f"{service}: append-only grants verified")

    if service == "ledger":
        for table in (
            "accounts", "account_balances",
            "reservations", "journals", "journal_lines"
        ):
            for privilege in ("INSERT", "UPDATE"):
                assert value(database, app, f"""
                    SELECT has_table_privilege(
                        current_user,
                        'public.{table}',
                        '{privilege}'
                    );
                """) == "f"

        record("ledger: direct financial writes denied")



def validate_migration_resilience():
    import concurrent.futures
    import shutil

    database = "ledger"
    owner = "ledger_migration"

    original = (
        ROOT / "services/ledger/infrastructure/migrations"
    )

    with tempfile.TemporaryDirectory(
        prefix="wbs00601-migration-"
    ) as temporary:
        directory = Path(temporary)

        migrations = sorted(original.glob("V*.sql"))

        assert migrations

        for migration in migrations:
            shutil.copyfile(
                migration, directory / migration.name
            )

        versions = [
            int(migration.name.split("__", 1)[0][1:])
            for migration in migrations
        ]

        rollback_version = max(versions) + 1
        concurrency_version = rollback_version + 1

        initial = directory / "V001__initial_schema.sql"

        initial.write_text(
            initial.read_text() + "\n-- tampered migration\n"
        )

        result = migrate(
            directory, database, owner, check=False
        )

        assert result.returncode != 0
        assert "Historical migration mismatch" in result.stderr

        record("Migration: historical checksum tampering rejected")

        shutil.copyfile(
            original / initial.name, initial
        )

        second = directory / (
            f"V{rollback_version:03d}__validation_probe.sql"
        )

        second.write_text("""
CREATE TABLE migration_rollback_probe (
    id INTEGER PRIMARY KEY
);

INSERT INTO migration_rollback_probe VALUES (1);
INSERT INTO migration_rollback_probe VALUES (1);
""")

        result = migrate(
            directory, database, owner, check=False
        )

        assert result.returncode != 0
        assert "duplicate key" in result.stderr.lower()

        assert value(database, owner, """
            SELECT to_regclass(
                'public.migration_rollback_probe'
            ) IS NULL;
        """) == "t"

        assert value(database, owner, """
            SELECT count(*)
            FROM migration_control.schema_migrations;
        """) == str(len(migrations))

        record("Migration: failed DDL and DML rolled back")
        record("Migration: failed version not recorded")

        second.write_text("""
CREATE TABLE migration_rollback_probe (
    id INTEGER PRIMARY KEY
);

INSERT INTO migration_rollback_probe VALUES (1);
""")

        result = migrate(directory, database, owner)

        assert f"APPLIED: {second.name}" in result.stdout

        assert value(database, owner, """
            SELECT count(*) FROM migration_rollback_probe;
        """) == "1"

        record("Migration: corrected migration successfully retried")

        third = directory / (
            f"V{concurrency_version:03d}__concurrency_probe.sql"
        )

        third.write_text("""
SELECT pg_sleep(2);

CREATE TABLE migration_concurrency_probe (
    id INTEGER PRIMARY KEY
);

INSERT INTO migration_concurrency_probe VALUES (1);
""")

        with concurrent.futures.ThreadPoolExecutor(
            max_workers=2
        ) as executor:
            futures = [
                executor.submit(
                    migrate, directory, database, owner
                )
                for _ in range(2)
            ]

            results = [
                future.result(timeout=60)
                for future in futures
            ]

        output = "\n".join(
            result.stdout for result in results
        )

        assert output.count(
            f"APPLIED: {third.name}"
        ) == 1

        assert output.count(
            f"SKIPPED: {third.name}"
        ) == 1

        assert value(database, owner, """
            SELECT count(*)
            FROM migration_control.schema_migrations;
        """) == str(len(migrations) + 2)

        assert value(database, owner, """
            SELECT count(*)
            FROM migration_concurrency_probe;
        """) == "1"

        record("Migration: concurrent execution serialized")
        record("Migration: concurrent version recorded exactly once")


def validate_data_constraints():
    database = "ledger"
    owner = "ledger_migration"


    sql(database, owner, """
        INSERT INTO accounts (
            account_id, customer_id,
            account_type, currency
        ) VALUES (
            '00000000-0000-4000-8000-000000000001', '00000000-0000-4000-8000-000000000002',
            'CUSTOMER', 'CAD'
        );

        INSERT INTO account_balances (
            account_id, currency, posted_balance
        ) VALUES (
            '00000000-0000-4000-8000-000000000001', 'CAD', 100.1234
        );
    """)

    assert value(database, owner, """
        SELECT posted_balance
        FROM account_balances
        WHERE account_id = '00000000-0000-4000-8000-000000000001';
    """) == "100.1234"

    record("Ledger: exact monetary precision preserved")

    denied(database, owner, """
        UPDATE account_balances
        SET reserved_balance = -1
        WHERE account_id = '00000000-0000-4000-8000-000000000001';
    """, "check constraint")

    record("Ledger: negative reserved balance rejected")

    denied(database, owner, """
        UPDATE account_balances
        SET currency = 'USD'
        WHERE account_id = '00000000-0000-4000-8000-000000000001';
    """, "foreign key constraint")

    record("Ledger: account currency mismatch rejected")

    denied(database, owner, """
        INSERT INTO accounts (
            account_id, customer_id,
            account_type, currency
        ) VALUES (
            '00000000-0000-4000-8000-000000000001', '00000000-0000-4000-8000-000000000002',
            'CUSTOMER', 'CAD'
        );
    """, "duplicate key")

    record("Ledger: duplicate account rejected")

    denied(database, owner, """
        INSERT INTO accounts (
            account_id, account_type, currency
        ) VALUES (
            '00000000-0000-4000-8000-000000000003',
            'CUSTOMER', 'CAD'
        );
    """, "check constraint")

    record("Ledger: customer ownership constraint enforced")

    denied(database, owner, """
        UPDATE accounts
        SET status = 'INVALID'
        WHERE account_id = '00000000-0000-4000-8000-000000000001';
    """, "check constraint")

    record("Ledger: invalid account status rejected")

    denied(database, owner, """
        INSERT INTO accounts (
            account_id, account_type, currency
        ) VALUES (
            '00000000-0000-4000-8000-000000000004',
            'CLEARING', 'cad'
        );
    """, "check constraint")

    record("Ledger: malformed currency rejected")

    denied(database, owner, """
        INSERT INTO reservations (
            reservation_id, operation_id,
            transaction_id, product,
            account_id, currency, amount
        ) VALUES (
            '00000000-0000-4000-8000-000000000010',
            '00000000-0000-4000-8000-000000000011',
            '00000000-0000-4000-8000-000000000012',
            'GMT', '00000000-0000-4000-8000-000000000001', 'CAD', 0
        );
    """, "check constraint")

    record("Ledger: zero-value reservation rejected")

    denied(database, "ledger_app", """
        UPDATE account_balances
        SET posted_balance = 999999
        WHERE account_id = '00000000-0000-4000-8000-000000000001';
    """, "permission denied")

    record("Ledger: unauthorized balance modification rejected")

    assert value(database, owner, """
        SELECT posted_balance
        FROM account_balances
        WHERE account_id = '00000000-0000-4000-8000-000000000001';
    """) == "100.1234"

    record("Ledger: balance unchanged after rejected operations")

    for service in ("gmt", "wire"):
        role = service + "_app"

        insert = """
            INSERT INTO payments (
                transaction_id, customer_id, account_id,
                idempotency_key, request_hash,
                source_currency, destination_currency,
                principal
            ) VALUES (
                '00000000-0000-4000-8000-000000000020',
                '00000000-0000-4000-8000-000000000002', '00000000-0000-4000-8000-000000000001',
                'synthetic-request-001',
                repeat('a', 64),
                'CAD', 'USD', 100.1234
            );
        """

        sql(service, role, insert)

        duplicate = insert.replace(
            "00000000-0000-4000-8000-000000000020",
            "00000000-0000-4000-8000-000000000021"
        )

        denied(
            service, role, duplicate,
            "duplicate key"
        )

        record(f"{service}: duplicate idempotency key rejected")

        denied(service, role, """
            UPDATE payments SET principal = -100;
        """, "check constraint")

        record(f"{service}: negative principal rejected")

        denied(service, role, """
            UPDATE payments SET state = 'PENDING';
        """, "check constraint")

        record(f"{service}: pending reason required")

        assert value(service, role, """
            SELECT principal FROM payments;
        """) == "100.1234"

        record(f"{service}: exact amount retained")


def main():
    created_volume = False
    created_container = False

    try:
        image = json.loads(run([
            "docker", "image", "inspect", IMAGE
        ]).stdout)[0]

        assert image["Architecture"] == "arm64"
        assert image["Os"] == "linux"

        with tempfile.TemporaryDirectory(
            prefix="wbs00601-secret-"
        ) as temporary:
            secret = Path(temporary) / "password"
            secret.write_text(secrets.token_hex(32))
            secret.chmod(0o600)

            run(["docker", "volume", "create", VOLUME])
            created_volume = True

            run([
                "docker", "run", "-d",
                "--name", CONTAINER,
                "--platform", "linux/arm64",
                "--pull", "never",
                "--network", "none",
                "--memory", "96m",
                "--memory-swap", "96m",
                "--cpus", "0.25",
                "--security-opt", "no-new-privileges",
                "-e", "POSTGRES_USER=postgres",
                "-e", "POSTGRES_DB=postgres",
                "-e", "POSTGRES_PASSWORD_FILE=/run/secrets/db_password",
                "-e", "POSTGRES_INITDB_ARGS=--auth-local=trust --auth-host=scram-sha-256",
                "-v", f"{secret}:/run/secrets/db_password:ro",
                "-v", f"{VOLUME}:/var/lib/postgresql/data",
                IMAGE,
                "-c", "shared_buffers=16MB",
                "-c", "max_connections=10",
                "-c", "work_mem=1MB",
                "-c", "maintenance_work_mem=8MB"
            ])

            created_container = True

            deadline = time.monotonic() + 120

            while time.monotonic() < deadline:
                ready = run([
                    "docker", "exec", CONTAINER,
                    "pg_isready", "-U", "postgres",
                    "-d", "postgres"
                ], check=False)

                if ready.returncode == 0:
                    probe = sql(
                        "postgres", "postgres",
                        "SELECT 1;", check=False
                    )

                    if probe.returncode == 0:
                        break

                time.sleep(2)
            else:
                raise RuntimeError(
                    "PostgreSQL readiness timeout"
                )

            record("PostgreSQL readiness")

            assert value("postgres", "postgres", """
                SELECT current_setting('server_version_num')::int
                    BETWEEN 170000 AND 179999;
            """) == "t"

            record("PostgreSQL major version 17")

            sql("postgres", "postgres", """
                REVOKE CONNECT ON DATABASE postgres FROM PUBLIC;
                REVOKE CONNECT ON DATABASE template1 FROM PUBLIC;
            """)

            for service, expected_tables in SERVICES.items():
                validate_service(service, expected_tables)

            for source in SERVICES:
                role = source.replace("-", "_") + "_app"

                for target in SERVICES:
                    if source == target:
                        continue

                    database = target.replace("-", "_")

                    denied(
                        database, role,
                        "SELECT 1;",
                        "permission denied"
                    )

                    record(f"Cross-database denial: {source} -> {target}")

            validate_data_constraints()
            validate_migration_resilience()

            runtime = json.loads(run([
                "docker", "inspect", CONTAINER
            ]).stdout)[0]

            assert runtime["HostConfig"]["NetworkMode"] == "none"
            assert runtime["HostConfig"]["Memory"] == 96 * 1024 * 1024
            assert runtime["HostConfig"]["NanoCpus"] == 250000000
            assert runtime["RestartCount"] == 0
            assert not runtime["State"]["OOMKilled"]

            record("Resource limits and runtime continuity")

    finally:
        if created_container:
            result = run([
                "docker", "rm", "-f", CONTAINER
            ], check=False)

            if result.returncode:
                CLEANUP_ERRORS.append("Container removal failed")

        if created_volume:
            result = run([
                "docker", "volume", "rm", VOLUME
            ], check=False)

            if result.returncode:
                CLEANUP_ERRORS.append("Volume removal failed")

        print("=== CLEANUP ===", flush=True)

        if CLEANUP_ERRORS:
            raise RuntimeError(str(CLEANUP_ERRORS))

        print("PASS: Temporary runtime resources removed")

    print("=== ACCEPTANCE SUMMARY ===")

    print(json.dumps({
        "services_validated": len(SERVICES),
        "business_tables": sum(SERVICES.values()),
        "checks_passed": len(CHECKS),
        "cross_database_denials": 72,
        "cleanup": "PASS",
        "publication_authorized": False,
        "deployment_authorized": False
    }, indent=2))


if __name__ == "__main__":
    main()
