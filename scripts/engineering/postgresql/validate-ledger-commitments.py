#!/usr/bin/env python3
"""WBS-006.04 isolated financial commitment acceptance."""

import importlib.util
import json
import secrets
import tempfile
import time
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

spec = importlib.util.spec_from_file_location(
    "reservation_validation",
    Path(__file__).with_name(
        "validate-ledger-reservations.py"
    )
)

res = importlib.util.module_from_spec(spec)
spec.loader.exec_module(res)

posting = res.posting
base = res.base

suffix = secrets.token_hex(5)
base.CONTAINER = f"wbs00604-com-{suffix}"
base.VOLUME = f"wbs00604-com-data-{suffix}"

run = base.run
record = base.record
query = res.query
scalar = res.scalar
new_id = res.new_id
snapshot = res.snapshot

IMAGE = res.IMAGE
DATABASE = res.DATABASE
OWNER = res.OWNER


def commitment(reservation, clearing):
    return {
        "operation_id": new_id(),
        "journal_id": new_id(),
        "event_id": new_id(),
        "reservation_id": reservation["reservation_id"],
        "transaction_id": reservation["transaction_id"],
        "product": reservation["product"],
        "customer_account": reservation["account_id"],
        "clearing_account": clearing["account_id"],
        "currency": reservation["currency"],
    }


def commit(request, check=True):
    return query("""
        SELECT public.commit_reserved_funds(
            :'operation_id'::uuid,
            :'journal_id'::uuid,
            :'event_id'::uuid,
            :'reservation_id'::uuid,
            :'transaction_id'::uuid,
            :'product',
            :'customer_account'::uuid,
            :'clearing_account'::uuid,
            :'currency'
        );
    """, request, check=check)


def expect_state(customer, posted, reserved, version):
    actual = res.state(customer)

    expected = (
        Decimal(posted),
        Decimal(reserved),
        Decimal(posted) - Decimal(reserved),
        version,
    )

    assert actual == expected, (actual, expected)

    print(
        "Customer state:",
        "posted=", actual[0],
        "reserved=", actual[1],
        "available=", actual[2],
        "version=", actual[3],
    )


def reservation_status(request):
    return scalar("""
        SELECT status
        FROM public.reservations
        WHERE reservation_id = :'reservation_id'::uuid;
    """, request)


def count_records():
    result = scalar("""
        SELECT
            (SELECT count(*) FROM public.journals),
            (SELECT count(*) FROM public.journal_lines),
            (SELECT count(*) FROM public.outbox_events);
    """)

    return tuple(int(value) for value in result.split("|"))


def expect_commitment(request, amount):
    assert scalar("""
        SELECT count(*)
        FROM public.journals
        WHERE journal_id = :'journal_id'::uuid
          AND operation_id = :'operation_id'::uuid
          AND transaction_id = :'transaction_id'::uuid
          AND product = :'product'
          AND posting_type = 'DEBIT_COMMITMENT'
          AND original_journal_id IS NULL;
    """, request) == "1"

    lines = json.loads(scalar("""
        SELECT jsonb_agg(
            jsonb_build_object(
                'line_number', line_number,
                'account_id', account_id,
                'direction', direction,
                'currency', currency,
                'amount', amount::text
            )
            ORDER BY line_number
        )
        FROM public.journal_lines
        WHERE journal_id = :'journal_id'::uuid;
    """, request))

    assert len(lines) == 2

    assert lines[0]["line_number"] == 1
    assert lines[0]["account_id"] == request["customer_account"]
    assert lines[0]["direction"] == "DEBIT"

    assert lines[1]["line_number"] == 2
    assert lines[1]["account_id"] == request["clearing_account"]
    assert lines[1]["direction"] == "CREDIT"

    for line in lines:
        assert line["currency"] == request["currency"]
        assert Decimal(line["amount"]) == Decimal(amount)

    assert scalar("""
        SELECT count(*)
        FROM public.reservations
        WHERE reservation_id = :'reservation_id'::uuid
          AND status = 'CONSUMED'
          AND resolved_at IS NOT NULL;
    """, request) == "1"

    event = json.loads(scalar("""
        SELECT to_jsonb(e)
        FROM public.outbox_events e
        WHERE event_id = :'event_id'::uuid;
    """, request))

    assert event["aggregate_id"] == request["transaction_id"]
    assert event["event_type"] == "ledger.debit_committed.v1"
    assert event["published_at"] is None
    assert event["attempt_count"] == 0

    expected_payload = {
        "schema_version": 1,
        "operation_id": request["operation_id"],
        "journal_id": request["journal_id"],
        "reservation_id": request["reservation_id"],
        "transaction_id": request["transaction_id"],
        "product": request["product"],
        "customer_account_id": request["customer_account"],
        "clearing_account_id": request["clearing_account"],
        "currency": request["currency"],
        "amount": str(Decimal(amount).quantize(
            Decimal("0.0001")
        )),
    }

    assert event["payload"] == expected_payload, event["payload"]


def validate_commitments():
    customer = posting.account("CUSTOMER")
    settlement = posting.account("SETTLEMENT")
    gmt_clearing = posting.account(
        "CLEARING", product="GMT"
    )
    wire_clearing = posting.account(
        "CLEARING", product="WIRE"
    )
    usd_clearing = posting.account(
        "CLEARING", currency="USD", product="GMT"
    )

    for account in (
        customer, settlement, gmt_clearing,
        wire_clearing, usd_clearing
    ):
        posting.create_account(account)

    opening = posting.posting(
        customer, settlement, "1000.0000"
    )

    posting.post_opening(opening)

    expect_state(customer, "1000", "0", 1)
    assert count_records() == (1, 2, 0)

    record("Opening financial state established")

    gmt = res.reservation(
        customer, "GMT", "700.0000"
    )
    wire = res.reservation(
        customer, "WIRE", "200.0000"
    )

    assert res.reserve(gmt).stdout.strip() == "ACTIVE"
    expect_state(customer, "1000", "700", 2)

    assert res.reserve(wire).stdout.strip() == "ACTIVE"
    expect_state(customer, "1000", "900", 3)

    assert count_records() == (1, 2, 0)

    record("Independent GMT and Wire holds established")

    gmt_commit = commitment(gmt, gmt_clearing)
    wire_commit = commitment(wire, wire_clearing)

    res.reject_unchanged(
        commit,
        {
            **gmt_commit,
            "clearing_account": wire_clearing["account_id"],
        },
        "Invalid commitment accounts"
    )

    res.reject_unchanged(
        commit,
        {
            **gmt_commit,
            "clearing_account": settlement["account_id"],
        },
        "Invalid commitment accounts"
    )

    res.reject_unchanged(
        commit,
        {
            **gmt_commit,
            "clearing_account": usd_clearing["account_id"],
        },
        "Invalid commitment accounts"
    )

    res.reject_unchanged(
        commit,
        {**gmt_commit, "currency": "USD"},
        "Commitment reservation identity conflict"
    )

    res.reject_unchanged(
        commit,
        {**gmt_commit, "currency": "cad"},
        "Invalid commitment input"
    )

    res.reject_unchanged(
        commit,
        {**gmt_commit, "product": "WIRE"},
        "Commitment reservation identity conflict"
    )

    res.reject_unchanged(
        commit,
        {**gmt_commit, "transaction_id": new_id()},
        "Commitment reservation identity conflict"
    )

    res.reject_unchanged(
        commit,
        {**gmt_commit, "reservation_id": new_id()},
        "Commitment reservation not found"
    )

    record("COM-10/11: Account and currency controls")

    assert commit(gmt_commit).stdout.strip() == (
        gmt_commit["journal_id"]
    )

    expect_state(customer, "300", "200", 4)

    assert reservation_status(gmt) == "CONSUMED"
    assert reservation_status(wire) == "ACTIVE"

    assert posting.balance(
        gmt_clearing["account_id"]
    ) == Decimal("700")

    assert posting.balance(
        wire_clearing["account_id"]
    ) == Decimal("0")

    assert count_records() == (2, 4, 1)

    expect_commitment(gmt_commit, "700.0000")

    record("COM-01: GMT commitment")
    record("COM-03: Balanced accounting journal")
    record("COM-04: Available balance preserved")
    record("COM-05: Reservation consumed exactly once")
    record("COM-12: Durable outbox event")

    before = snapshot()

    assert commit(gmt_commit).stdout.strip() == (
        gmt_commit["journal_id"]
    )

    assert snapshot() == before

    record("COM-06: Identical commitment replay")

    res.reject_unchanged(
        commit,
        {**gmt_commit, "journal_id": new_id()},
        "Conflicting commitment operation"
    )

    res.reject_unchanged(
        commit,
        {**gmt_commit, "event_id": new_id()},
        "Conflicting commitment evidence"
    )

    record("COM-07: Conflicting commitment replay")

    res.reject_unchanged(
        commit,
        commitment(gmt, gmt_clearing),
        "Reservation cannot be committed"
    )

    res.reject_unchanged(
        res.release,
        gmt,
        "Reservation cannot be released"
    )

    record("COM-09: Duplicate commitment prevented")

    assert commit(wire_commit).stdout.strip() == (
        wire_commit["journal_id"]
    )

    expect_state(customer, "100", "0", 5)

    assert reservation_status(wire) == "CONSUMED"

    assert posting.balance(
        gmt_clearing["account_id"]
    ) == Decimal("700")

    assert posting.balance(
        wire_clearing["account_id"]
    ) == Decimal("200")

    expect_commitment(wire_commit, "200.0000")

    assert count_records() == (3, 6, 2)

    record("COM-02: Wire commitment")

    released = res.reservation(
        customer, "GMT", "25.0000"
    )

    assert res.reserve(released).stdout.strip() == "ACTIVE"
    assert res.release(released).stdout.strip() == "RELEASED"

    expect_state(customer, "100", "0", 7)

    res.reject_unchanged(
        commit,
        commitment(released, gmt_clearing),
        "Reservation cannot be committed"
    )

    record("COM-08: Released reservation rejected")

    assert posting.balance(
        settlement["account_id"]
    ) == Decimal("1000")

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
        ) discrepancies;
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM public.reservations
        WHERE status = 'ACTIVE';
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM public.account_balances
        WHERE reserved_balance <> 0;
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM (
            SELECT product, transaction_id
            FROM public.journals
            WHERE posting_type = 'DEBIT_COMMITMENT'
            GROUP BY product, transaction_id
            HAVING count(*) > 1
        ) duplicates;
    """) == "0"

    assert count_records() == (3, 6, 2)

    record("Zero financial discrepancies")
    record("Zero duplicate commitments")
    record("Zero residual active reservations")

    print("=== FINANCIAL ACCEPTANCE OUTCOME ===")
    print("Customer posted balance: CAD 100.0000")
    print("Customer reserved balance: CAD 0.0000")
    print("GMT clearing balance: CAD 700.0000")
    print("Wire clearing balance: CAD 200.0000")
    print("Settlement asset balance: CAD 1000.0000")
    print("Journals: 3")
    print("Journal lines: 6")
    print("Outbox events: 2")
    print("Financial discrepancies: 0")




def validate_resilience():
    import concurrent.futures

    customer = posting.account("CUSTOMER")
    settlement = posting.account("SETTLEMENT")
    clearing = posting.account("CLEARING")

    for account in (customer, settlement, clearing):
        posting.create_account(account)

    posting.post_opening(
        posting.posting(customer, settlement, "1000.0000")
    )

    signature = (
        "public.commit_reserved_funds("
        "uuid,uuid,uuid,uuid,uuid,text,uuid,uuid,text)"
    )

    assert scalar("""
        SELECT has_function_privilege(
            'ledger_app', :'signature', 'EXECUTE'
        );
    """, {"signature": signature}) == "f"

    assert scalar("""
        SELECT has_function_privilege(
            current_user, :'signature', 'EXECUTE'
        );
    """, {"signature": signature}) == "t"

    assert scalar("""
        SELECT NOT prosecdef
        FROM pg_proc
        WHERE oid = :'signature'::regprocedure;
    """, {"signature": signature}) == "t"

    assert scalar("""
        SELECT count(*)
        FROM pg_proc p,
             LATERAL aclexplode(
                 COALESCE(
                     p.proacl,
                     acldefault('f', p.proowner)
                 )
             ) a
        WHERE p.oid = :'signature'::regprocedure
          AND a.grantee = 0
          AND a.privilege_type = 'EXECUTE';
    """, {"signature": signature}) == "0"

    before = snapshot()

    base.denied(
        DATABASE, "ledger_app",
        """
        SELECT public.commit_reserved_funds(
            NULL::uuid, NULL::uuid, NULL::uuid,
            NULL::uuid, NULL::uuid, 'GMT',
            NULL::uuid, NULL::uuid, 'CAD'
        );
        """,
        "permission denied"
    )

    assert snapshot() == before

    record("COM-16: Owner-only execution enforced")

    request = res.reservation(
        customer, "GMT", "250.1234"
    )

    assert res.reserve(request).stdout.strip() == "ACTIVE"

    operation = commitment(request, clearing)

    expect_state(customer, "1000", "250.1234", 2)

    query("""
        CREATE FUNCTION public.test_commitment_failure()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $test$
        BEGIN
            RAISE EXCEPTION 'Injected clearing credit failure';
        END;
        $test$;

        CREATE TRIGGER test_commitment_failure
        BEFORE UPDATE ON public.account_balances
        FOR EACH ROW
        WHEN (NEW.posted_balance > OLD.posted_balance)
        EXECUTE FUNCTION public.test_commitment_failure();
    """)

    try:
        res.reject_unchanged(
            commit, operation,
            "Injected clearing credit failure"
        )
    finally:
        query("""
            DROP TRIGGER test_commitment_failure
                ON public.account_balances;

            DROP FUNCTION public.test_commitment_failure();
        """)

    expect_state(customer, "1000", "250.1234", 2)

    assert reservation_status(request) == "ACTIVE"

    assert posting.balance(
        clearing["account_id"]
    ) == Decimal("0")

    record("COM-13: Financial posting failure rolled back")

    query("""
        CREATE FUNCTION public.test_outbox_failure()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $test$
        BEGIN
            RAISE EXCEPTION 'Injected outbox insertion failure';
        END;
        $test$;

        CREATE TRIGGER test_outbox_failure
        BEFORE INSERT ON public.outbox_events
        FOR EACH ROW
        EXECUTE FUNCTION public.test_outbox_failure();
    """)

    try:
        res.reject_unchanged(
            commit, operation,
            "Injected outbox insertion failure"
        )
    finally:
        query("""
            DROP TRIGGER test_outbox_failure
                ON public.outbox_events;

            DROP FUNCTION public.test_outbox_failure();
        """)

    expect_state(customer, "1000", "250.1234", 2)

    assert reservation_status(request) == "ACTIVE"

    assert posting.balance(
        clearing["account_id"]
    ) == Decimal("0")

    record("COM-14: Outbox failure rolled back all financial changes")

    assert commit(operation).stdout.strip() == (
        operation["journal_id"]
    )

    expect_state(customer, "749.8766", "0", 3)

    assert posting.balance(
        clearing["account_id"]
    ) == Decimal("250.1234")

    expect_commitment(operation, "250.1234")

    record("COM-15: Same operation successfully retried")
    record("COM-11: Exact four-decimal commitment preserved")

    before = snapshot()

    assert commit(operation).stdout.strip() == (
        operation["journal_id"]
    )

    assert snapshot() == before

    record("Retry after successful recovery remains idempotent")

    # Synthetic publication marker update only.
    # No actual broker publication is performed.
    query("""
        UPDATE public.outbox_events
        SET published_at = clock_timestamp(),
            attempt_count = 1
        WHERE event_id = :'event_id'::uuid;
    """, operation)

    before = snapshot()

    assert commit(operation).stdout.strip() == (
        operation["journal_id"]
    )

    assert snapshot() == before

    record("Replay preserves existing publication metadata")

    duplicate = {
        **operation,
        "operation_id": new_id(),
        "journal_id": new_id(),
    }

    before = snapshot()

    result = query("""
        INSERT INTO public.journals (
            journal_id, operation_id, transaction_id,
            product, posting_type
        )
        VALUES (
            :'journal_id'::uuid,
            :'operation_id'::uuid,
            :'transaction_id'::uuid,
            :'product',
            'DEBIT_COMMITMENT'
        );
    """, duplicate, check=False)

    res.rejected(
        result, "uq_ledger_debit_commitment"
    )

    assert snapshot() == before

    record("Persistent commitment uniqueness independently enforced")

    # Verify reuse of an existing event ID is rejected.
    pending = res.reservation(
        customer, "GMT", "100.0000"
    )

    assert res.reserve(pending).stdout.strip() == "ACTIVE"

    pending_commit = commitment(pending, clearing)

    res.reject_unchanged(
        commit,
        {
            **pending_commit,
            "event_id": operation["event_id"],
        },
        "Commitment identity conflict"
    )

    record("Duplicate outbox event identity rejected")

    # Deliberately hold the clearing account lock.
    # This measures client-observed contention response,
    # not normal transaction processing latency.
    lock_name = "wbs00604-lock-" + secrets.token_hex(5)

    def hold_lock():
        return query("""
            SELECT set_config(
                'application_name', :'lock_name', false
            );

            BEGIN;

            SELECT account_id
            FROM public.accounts
            WHERE account_id = :'account_id'::uuid
            FOR UPDATE;

            SELECT pg_sleep(5);

            ROLLBACK;
        """, {
            "lock_name": lock_name,
            "account_id": clearing["account_id"],
        })

    before = snapshot()

    with concurrent.futures.ThreadPoolExecutor(
        max_workers=1
    ) as executor:
        holder = executor.submit(hold_lock)

        deadline = time.monotonic() + 4

        while time.monotonic() < deadline:
            ready = scalar("""
                SELECT count(*)
                FROM pg_stat_activity
                WHERE application_name = :'lock_name'
                  AND wait_event = 'PgSleep';
            """, {"lock_name": lock_name})

            if ready == "1":
                break

            if holder.done():
                holder.result()
                raise RuntimeError("Lock holder exited early")

            time.sleep(0.05)
        else:
            raise RuntimeError("Lock holder readiness timeout")

        started = time.monotonic()

        result = query("""
            \\set VERBOSITY verbose

            SELECT public.commit_reserved_funds(
                :'operation_id'::uuid,
                :'journal_id'::uuid,
                :'event_id'::uuid,
                :'reservation_id'::uuid,
                :'transaction_id'::uuid,
                :'product',
                :'customer_account'::uuid,
                :'clearing_account'::uuid,
                :'currency'
            );
        """, pending_commit, check=False)

        elapsed_ms = (
            time.monotonic() - started
        ) * 1000

        assert result.returncode != 0
        assert "55P03" in result.stderr, result.stderr
        assert "insufficient" not in result.stderr.lower()
        assert not holder.done()

        print(
            "Configured per-lock timeout: 500 ms"
        )

        print(
            f"Client-observed contention response: "
            f"{elapsed_ms:.2f} ms"
        )

        assert snapshot() == before

        holder.result()

    assert reservation_status(pending) == "ACTIVE"

    record("COM-17: Technical lock timeout without mutation")

    assert commit(pending_commit).stdout.strip() == (
        pending_commit["journal_id"]
    )

    expect_state(customer, "649.8766", "0", 5)

    assert posting.balance(
        clearing["account_id"]
    ) == Decimal("350.1234")

    expect_commitment(pending_commit, "100.0000")

    record("COM-17: Successful commitment after lock release")

    assert posting.balance(
        settlement["account_id"]
    ) == Decimal("1000")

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
        ) discrepancies;
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM public.account_balances b
        WHERE b.reserved_balance <> (
            SELECT COALESCE(sum(r.amount), 0)
            FROM public.reservations r
            WHERE r.account_id = b.account_id
              AND r.status = 'ACTIVE'
        );
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM public.reservations
        WHERE status = 'ACTIVE';
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM public.accounts a
        JOIN public.account_balances b
          ON a.account_id = b.account_id
        WHERE a.account_type = 'CUSTOMER'
          AND b.posted_balance - b.reserved_balance < 0;
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM pg_trigger
        WHERE tgname IN (
            'test_commitment_failure',
            'test_outbox_failure'
        );
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM pg_proc
        WHERE proname IN (
            'test_commitment_failure',
            'test_outbox_failure'
        );
    """) == "0"

    assert count_records() == (6, 12, 4)

    record("Extended financial reconciliation: zero discrepancies")
    record("All failure-injection controls removed")

    print("=== EXTENDED FINANCIAL OUTCOME ===")
    print("Customer posted balance: CAD 649.8766")
    print("Customer reserved balance: CAD 0.0000")
    print("GMT clearing balance: CAD 350.1234")
    print("Settlement asset balance: CAD 1000.0000")
    print("Combined journals: 6")
    print("Combined journal lines: 12")
    print("Combined outbox events: 4")
    print("Financial discrepancies: 0")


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
            prefix="wbs00604-com-secret-"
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

            assert "APPLIED: V004__ledger_debit_commitment.sql" in result.stdout

            query((directory / "permissions.sql").read_text())

            record("Ledger migrations and permission policy applied")

            validate_commitments()
            validate_resilience()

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
        "activity": "WBS-006.04",
        "validation": "financial-commitments",
        "checks_passed": len(base.CHECKS),
        "status": "PASS",
        "publication_authorized": False,
        "deployment_authorized": False
    }, indent=2))


if __name__ == "__main__":
    main()
