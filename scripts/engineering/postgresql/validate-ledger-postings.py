#!/usr/bin/env python3
"""WBS-006.02 isolated ledger financial acceptance."""

import importlib.util
import json
import os
import secrets
import tempfile
import time
import uuid
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

spec = importlib.util.spec_from_file_location(
    "schema_validation",
    Path(__file__).with_name("validate-service-schemas.py")
)

base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)

suffix = secrets.token_hex(5)
base.CONTAINER = f"wbs00602-fin-{suffix}"
base.VOLUME = f"wbs00602-fin-data-{suffix}"

run = base.run
record = base.record

DATABASE = "ledger"
OWNER = "ledger_migration"
IMAGE = os.environ["POSTGRES_VALIDATION_IMAGE"]


def new_id():
    return str(uuid.uuid4())


def query(statement, variables=None, check=True):
    args = [
        "docker", "exec", "-i", base.CONTAINER,
        "psql", "-X", "-w", "-qAt",
        "--set=ON_ERROR_STOP=1",
        "--username", OWNER,
        "--dbname", DATABASE
    ]

    for key, value in (variables or {}).items():
        args.extend(["--set", f"{key}={value}"])

    return run(args, statement, check=check)


def scalar(statement, variables=None):
    return query(statement, variables).stdout.strip()


def create_account(account, check=True):
    return query("""
        SELECT public.create_account(
            :'account_id'::uuid,
            NULLIF(:'customer_id', '')::uuid,
            :'account_type',
            NULLIF(:'product', ''),
            :'currency'
        );
    """, account, check=check)


def post_opening(posting, check=True):
    return query("""
        SELECT public.post_opening_balance(
            :'operation_id'::uuid,
            :'journal_id'::uuid,
            :'transaction_id'::uuid,
            :'customer_account'::uuid,
            :'settlement_account'::uuid,
            :'product',
            :'currency',
            :'amount'::numeric
        );
    """, posting, check=check)


def rejected(result, expected):
    assert result.returncode != 0, "Unexpected success"
    assert expected.lower() in result.stderr.lower(), result.stderr


def account(account_type, currency="CAD", product="GMT"):
    return {
        "account_id": new_id(),
        "customer_id": new_id() if account_type == "CUSTOMER" else "",
        "account_type": account_type,
        "product": "" if account_type == "CUSTOMER" else product,
        "currency": currency
    }


def posting(customer, settlement, amount="1000.0000"):
    return {
        "operation_id": new_id(),
        "journal_id": new_id(),
        "transaction_id": new_id(),
        "customer_account": customer["account_id"],
        "settlement_account": settlement["account_id"],
        "product": settlement["product"],
        "currency": customer["currency"],
        "amount": amount
    }


def balance(account_id):
    return Decimal(scalar("""
        SELECT posted_balance
        FROM public.account_balances
        WHERE account_id = :'account_id'::uuid;
    """, {"account_id": account_id}))


def snapshot():
    return scalar("""
        SELECT jsonb_build_object(
            'accounts', (
                SELECT jsonb_agg(to_jsonb(a) ORDER BY account_id)
                FROM public.accounts a
            ),
            'balances', (
                SELECT jsonb_agg(to_jsonb(b) ORDER BY account_id)
                FROM public.account_balances b
            ),
            'journals', (
                SELECT jsonb_agg(to_jsonb(j) ORDER BY journal_id)
                FROM public.journals j
            ),
            'lines', (
                SELECT jsonb_agg(
                    to_jsonb(l) ORDER BY journal_id, line_number
                )
                FROM public.journal_lines l
            ),
            'reservations', (
                SELECT count(*) FROM public.reservations
            ),
            'outbox', (
                SELECT count(*) FROM public.outbox_events
            )
        );
    """)


def validate():
    customer = account("CUSTOMER")
    settlement = account("SETTLEMENT")

    assert create_account(customer).stdout.strip() == customer["account_id"]
    assert balance(customer["account_id"]) == Decimal("0")
    record("FIN-01: Customer account initialized")

    assert create_account(settlement).stdout.strip() == settlement["account_id"]
    assert balance(settlement["account_id"]) == Decimal("0")
    record("FIN-02: Settlement account initialized")

    before = snapshot()
    create_account(customer)
    assert snapshot() == before
    record("FIN-03: Account retry is idempotent")

    conflicting = dict(customer, customer_id=new_id())
    rejected(
        create_account(conflicting, check=False),
        "Conflicting account identity"
    )
    assert snapshot() == before
    record("FIN-04: Conflicting account identity rejected")

    opening = posting(customer, settlement)

    assert post_opening(opening).stdout.strip() == opening["journal_id"]
    assert balance(customer["account_id"]) == Decimal("1000")
    assert balance(settlement["account_id"]) == Decimal("1000")

    assert scalar("""
        SELECT count(*)
        FROM public.journal_lines
        WHERE journal_id = :'journal_id'::uuid;
    """, opening) == "2"

    record("FIN-05: Opening balance and balanced journal")

    before = snapshot()

    assert post_opening(opening).stdout.strip() == opening["journal_id"]
    assert snapshot() == before
    record("FIN-06: Financial retry causes no duplicate posting")

    rejected(
        post_opening(dict(opening, amount="1001"), check=False),
        "Conflicting posting operation"
    )
    assert snapshot() == before
    record("FIN-07: Conflicting operation rejected")

    rejected(
        post_opening(posting(customer, settlement), check=False),
        "Customer opening balance already posted"
    )
    assert snapshot() == before
    record("FIN-08: Second opening deposit rejected")

    customer_two = account("CUSTOMER")
    usd_settlement = account("SETTLEMENT", "USD")
    clearing = account("CLEARING")

    for item in (customer_two, usd_settlement, clearing):
        create_account(item)

    before = snapshot()

    rejected(
        post_opening(
            posting(customer_two, usd_settlement),
            check=False
        ),
        "Invalid posting accounts"
    )
    assert snapshot() == before
    record("FIN-09: Currency mismatch rejected")

    rejected(
        post_opening(
            posting(customer_two, clearing),
            check=False
        ),
        "Invalid posting accounts"
    )
    assert snapshot() == before
    record("FIN-10: Incorrect posting account type rejected")

    query("""
        UPDATE public.accounts
        SET status = 'BLOCKED'
        WHERE account_id = :'account_id'::uuid;
    """, customer_two)

    before = snapshot()

    rejected(
        post_opening(
            posting(customer_two, settlement),
            check=False
        ),
        "Invalid posting accounts"
    )
    assert snapshot() == before
    record("FIN-11: Blocked account posting rejected")

    query("""
        UPDATE public.accounts
        SET status = 'ACTIVE'
        WHERE account_id = :'account_id'::uuid;
    """, customer_two)

    before = snapshot()

    for amount in (
        "0", "-1", "0.00001", "NaN",
        "Infinity", "-Infinity", "10000000000000000"
    ):
        rejected(
            post_opening(
                posting(customer_two, settlement, amount),
                check=False
            ),
            "Invalid opening posting parameters"
        )
        assert snapshot() == before
        record(f"FIN-12: Invalid amount rejected: {amount}")

    precise = posting(customer_two, settlement, "123.4567")
    post_opening(precise)

    assert balance(customer_two["account_id"]) == Decimal("123.4567")
    assert balance(settlement["account_id"]) == Decimal("1123.4567")
    record("FIN-13: Exact four-decimal accounting")

    customer_three = account("CUSTOMER")
    create_account(customer_three)

    before = snapshot()
    rollback_posting = posting(customer_three, settlement, "50")

    query("""
        BEGIN;

        SELECT public.post_opening_balance(
            :'operation_id'::uuid,
            :'journal_id'::uuid,
            :'transaction_id'::uuid,
            :'customer_account'::uuid,
            :'settlement_account'::uuid,
            :'product',
            :'currency',
            :'amount'::numeric
        );

        ROLLBACK;
    """, rollback_posting)

    assert snapshot() == before
    record("FIN-14: Transaction rollback preserves financial state")

    assert scalar("""
        SELECT count(*)
        FROM (
            SELECT journal_id, currency
            FROM public.journal_lines
            GROUP BY journal_id, currency
            HAVING sum(
                CASE direction
                    WHEN 'DEBIT' THEN amount
                    ELSE -amount
                END
            ) <> 0
        ) AS discrepancies;
    """) == "0"

    record("FIN-15: All journals balance independently by currency")

    assert scalar("""
        SELECT count(*)
        FROM public.account_balances b
        JOIN public.accounts a USING (account_id)
        LEFT JOIN (
            SELECT
                l.account_id,
                sum(
                    CASE
                        WHEN ac.account_type = 'SETTLEMENT'
                            AND l.direction = 'DEBIT'
                            THEN l.amount
                        WHEN ac.account_type = 'CUSTOMER'
                            AND l.direction = 'CREDIT'
                            THEN l.amount
                        ELSE -l.amount
                    END
                ) AS expected
            FROM public.journal_lines l
            JOIN public.accounts ac USING (account_id)
            GROUP BY l.account_id
        ) AS j USING (account_id)
        WHERE b.posted_balance <> coalesce(j.expected, 0)
           OR b.reserved_balance <> 0;
    """) == "0"

    assert scalar("""
        SELECT count(*) FROM public.journals;
    """) == "2"

    assert scalar("""
        SELECT count(*) FROM public.journal_lines;
    """) == "4"

    record("FIN-16: Authoritative balances reconcile to journals")

    print("=== FINAL FINANCIAL STATE ===")
    print(scalar("""
        SELECT jsonb_pretty(
            jsonb_build_object(
                'journals', (
                    SELECT count(*) FROM public.journals
                ),
                'journal_lines', (
                    SELECT count(*) FROM public.journal_lines
                ),
                'customer_liability', (
                    SELECT sum(b.posted_balance)
                    FROM public.account_balances b
                    JOIN public.accounts a USING (account_id)
                    WHERE a.account_type = 'CUSTOMER'
                ),
                'settlement_assets', (
                    SELECT sum(b.posted_balance)
                    FROM public.account_balances b
                    JOIN public.accounts a USING (account_id)
                    WHERE a.account_type = 'SETTLEMENT'
                )
            )
        );
    """))



def validate_extended():
    customer = account("CUSTOMER")
    settlement = account("SETTLEMENT")

    create_account(customer)
    create_account(settlement)

    # Test-only fault injection: force an error during balance
    # updates, after the journal and journal lines are inserted.
    query("""
        CREATE FUNCTION public.test_reject_balance_update()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $body$
        BEGIN
            RAISE EXCEPTION 'Synthetic balance update failure';
        END;
        $body$;

        CREATE TRIGGER test_balance_failure
        BEFORE UPDATE ON public.account_balances
        FOR EACH ROW
        EXECUTE FUNCTION public.test_reject_balance_update();
    """)

    before = snapshot()
    attempt = posting(customer, settlement, "75.1234")

    try:
        rejected(
            post_opening(attempt, check=False),
            "Synthetic balance update failure"
        )

        assert snapshot() == before

        assert scalar("""
            SELECT count(*)
            FROM public.journals
            WHERE operation_id = :'operation_id'::uuid;
        """, attempt) == "0"

        record(
            "FIN-17: Internal posting failure rolls back "
            "journal and balance changes"
        )

    finally:
        query("""
            DROP TRIGGER test_balance_failure
                ON public.account_balances;

            DROP FUNCTION public.test_reject_balance_update();
        """)

    assert post_opening(attempt).stdout.strip() == attempt["journal_id"]

    assert balance(customer["account_id"]) == Decimal("75.1234")
    assert balance(settlement["account_id"]) == Decimal("75.1234")

    record("FIN-18: Corrected operation retries exactly once")

    usd_customer = account("CUSTOMER", "USD")
    usd_settlement = account("SETTLEMENT", "USD", "WIRE")

    create_account(usd_customer)
    create_account(usd_settlement)

    usd_posting = posting(
        usd_customer, usd_settlement, "250.5678"
    )

    post_opening(usd_posting)

    assert balance(usd_customer["account_id"]) == Decimal("250.5678")
    assert balance(usd_settlement["account_id"]) == Decimal("250.5678")

    record("FIN-19: Independent USD opening posting")

    books = json.loads(scalar("""
        SELECT jsonb_object_agg(currency, totals)
        FROM (
            SELECT currency,
                jsonb_build_object(
                    'debits', sum(amount) FILTER (
                        WHERE direction = 'DEBIT'
                    ),
                    'credits', sum(amount) FILTER (
                        WHERE direction = 'CREDIT'
                    )
                ) AS totals
            FROM public.journal_lines
            GROUP BY currency
        ) AS books;
    """), parse_float=Decimal)

    assert set(books) == {"CAD", "USD"}

    assert books["CAD"]["debits"] == Decimal("1198.5801")
    assert books["CAD"]["credits"] == Decimal("1198.5801")

    assert books["USD"]["debits"] == Decimal("250.5678")
    assert books["USD"]["credits"] == Decimal("250.5678")

    record("FIN-20: CAD and USD books independently balanced")

    assert scalar("""
        SELECT count(*)
        FROM public.account_balances b
        JOIN public.accounts a USING (account_id)
        LEFT JOIN (
            SELECT l.account_id,
                sum(
                    CASE
                        WHEN ac.account_type = 'SETTLEMENT'
                            AND l.direction = 'DEBIT'
                            THEN l.amount
                        WHEN ac.account_type = 'CUSTOMER'
                            AND l.direction = 'CREDIT'
                            THEN l.amount
                        ELSE -l.amount
                    END
                ) AS expected
            FROM public.journal_lines l
            JOIN public.accounts ac USING (account_id)
            GROUP BY l.account_id
        ) AS j USING (account_id)
        WHERE b.posted_balance <> coalesce(j.expected, 0)
           OR b.reserved_balance <> 0;
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM public.journals;
    """) == "4"

    assert scalar("""
        SELECT count(*)
        FROM public.journal_lines;
    """) == "8"

    record("FIN-21: Extended journal and balance reconciliation")

    assert scalar("""
        SELECT count(*)
        FROM pg_trigger
        WHERE tgname = 'test_balance_failure';
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM pg_proc
        WHERE proname = 'test_reject_balance_update';
    """) == "0"

    record("FIN-22: Temporary fault injection removed")

    print("=== EXTENDED FINANCIAL STATE ===")

    for currency, totals in sorted(books.items()):
        print(
            currency,
            "debits:", totals["debits"],
            "credits:", totals["credits"],
            "difference:",
            totals["debits"] - totals["credits"]
        )


def main():
    metadata = json.loads(run([
        "docker", "image", "inspect", IMAGE
    ]).stdout)[0]

    assert metadata["Architecture"] == "arm64"
    assert metadata["Os"] == "linux"
    assert metadata["Id"] == IMAGE

    record("Exact isolated PostgreSQL image verified")

    volume_created = False
    container_created = False

    try:
        with tempfile.TemporaryDirectory(
            prefix="wbs00602-fin-secret-"
        ) as temporary:
            secret = Path(temporary) / "password"
            secret.write_text(secrets.token_hex(32))
            secret.chmod(0o600)

            run(["docker", "volume", "create", base.VOLUME])
            volume_created = True

            run([
                "docker", "run", "-d",
                "--name", base.CONTAINER,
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
                "-v", f"{base.VOLUME}:/var/lib/postgresql/data",
                IMAGE,
                "-c", "shared_buffers=16MB",
                "-c", "max_connections=10",
                "-c", "work_mem=1MB",
                "-c", "maintenance_work_mem=8MB"
            ])

            container_created = True

            deadline = time.monotonic() + 120

            while time.monotonic() < deadline:
                probe = base.sql(
                    "postgres", "postgres",
                    "SELECT 1;", check=False
                )
                if probe.returncode == 0:
                    break
                time.sleep(2)
            else:
                raise RuntimeError("PostgreSQL readiness timeout")

            record("PostgreSQL readiness")

            base.sql("postgres", "postgres", """
                CREATE ROLE ledger_migration LOGIN
                    NOSUPERUSER NOCREATEDB NOCREATEROLE
                    NOREPLICATION NOBYPASSRLS;

                CREATE ROLE ledger_app LOGIN
                    NOSUPERUSER NOCREATEDB NOCREATEROLE
                    NOREPLICATION NOBYPASSRLS;

                CREATE DATABASE ledger OWNER ledger_migration;

                REVOKE ALL ON DATABASE ledger FROM PUBLIC;

                GRANT CONNECT ON DATABASE ledger
                    TO ledger_migration, ledger_app;
            """)

            directory = ROOT / "services/ledger/infrastructure"

            result = base.migrate(
                directory / "migrations",
                DATABASE, OWNER
            )

            assert "APPLIED: V002__ledger_posting_functions.sql" in result.stdout

            query((directory / "permissions.sql").read_text())

            record("Ledger migrations and permission policy applied")

            validate()
            validate_extended()

            runtime = json.loads(run([
                "docker", "inspect", base.CONTAINER
            ]).stdout)[0]

            assert runtime["HostConfig"]["NetworkMode"] == "none"
            assert runtime["HostConfig"]["Memory"] == 96 * 1024 * 1024
            assert runtime["HostConfig"]["NanoCpus"] == 250000000
            assert runtime["RestartCount"] == 0
            assert not runtime["State"]["OOMKilled"]

            record("Runtime resource limits and continuity")

    finally:
        errors = []

        if container_created:
            result = run([
                "docker", "rm", "-f", base.CONTAINER
            ], check=False)

            if result.returncode:
                errors.append("Container cleanup failed")

        if volume_created:
            result = run([
                "docker", "volume", "rm", base.VOLUME
            ], check=False)

            if result.returncode:
                errors.append("Volume cleanup failed")

        if errors:
            raise RuntimeError(str(errors))

        record("Temporary runtime resources removed")

    print("=== ACCEPTANCE SUMMARY ===")

    print(json.dumps({
        "activity": "WBS-006.02",
        "validation": "financial-postings",
        "checks_passed": len(base.CHECKS),
        "status": "PASS",
        "publication_authorized": False,
        "deployment_authorized": False
    }, indent=2))


if __name__ == "__main__":
    main()
