#!/usr/bin/env python3
"""WBS-006.03 isolated reservation financial acceptance."""

import importlib.util
import json
import secrets
import tempfile
import time
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

spec = importlib.util.spec_from_file_location(
    "posting_validation",
    Path(__file__).with_name("validate-ledger-postings.py")
)

posting = importlib.util.module_from_spec(spec)
spec.loader.exec_module(posting)

base = posting.base
suffix = secrets.token_hex(5)
base.CONTAINER = f"wbs00603-res-{suffix}"
base.VOLUME = f"wbs00603-res-data-{suffix}"

run = base.run
record = base.record
query = posting.query
scalar = posting.scalar
new_id = posting.new_id
rejected = posting.rejected

IMAGE = posting.IMAGE
DATABASE = posting.DATABASE
OWNER = posting.OWNER


def reservation(customer, product, amount):
    return {
        "reservation_id": new_id(),
        "operation_id": new_id(),
        "transaction_id": new_id(),
        "product": product,
        "account_id": customer["account_id"],
        "currency": customer["currency"],
        "amount": amount,
    }


def reserve(request, check=True):
    return query("""
        SELECT public.reserve_funds(
            :'reservation_id'::uuid,
            :'operation_id'::uuid,
            :'transaction_id'::uuid,
            :'product',
            :'account_id'::uuid,
            :'currency',
            :'amount'::numeric
        );
    """, request, check=check)


def release(request, check=True):
    return query("""
        SELECT public.release_reservation(
            :'reservation_id'::uuid,
            :'transaction_id'::uuid,
            :'product',
            :'account_id'::uuid
        );
    """, request, check=check)


def state(customer):
    result = scalar("""
        SELECT posted_balance,
               reserved_balance,
               posted_balance - reserved_balance,
               version
        FROM public.account_balances
        WHERE account_id = :'account_id'::uuid;
    """, customer)

    posted, reserved, available, version = result.split("|")

    return (
        Decimal(posted),
        Decimal(reserved),
        Decimal(available),
        int(version),
    )


def expect_state(customer, reserved, version):
    actual = state(customer)
    expected = (
        Decimal("1000"),
        Decimal(reserved),
        Decimal("1000") - Decimal(reserved),
        version,
    )

    assert actual == expected, (actual, expected)

    print(
        "Financial state:",
        "posted=", actual[0],
        "reserved=", actual[1],
        "available=", actual[2],
        "version=", actual[3],
    )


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
            'reservations', (
                SELECT jsonb_agg(to_jsonb(r) ORDER BY reservation_id)
                FROM public.reservations r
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
            'outbox', (
                SELECT jsonb_agg(to_jsonb(e) ORDER BY event_id)
                FROM public.outbox_events e
            )
        );
    """)


def reject_unchanged(operation, request, expected):
    before = snapshot()

    rejected(operation(request, check=False), expected)

    assert snapshot() == before

    record("Rejected without financial mutation: " + expected)


def validate_reservations():
    customer = posting.account("CUSTOMER")
    settlement = posting.account("SETTLEMENT")

    posting.create_account(customer)
    posting.create_account(settlement)

    opening = posting.posting(
        customer, settlement, "1000.0000"
    )

    posting.post_opening(opening)

    initial_version = state(customer)[3]

    expect_state(customer, "0", initial_version)

    opening_books = scalar("""
        SELECT jsonb_build_object(
            'journals', (
                SELECT jsonb_agg(to_jsonb(j) ORDER BY journal_id)
                FROM public.journals j
            ),
            'lines', (
                SELECT jsonb_agg(
                    to_jsonb(l) ORDER BY journal_id, line_number
                )
                FROM public.journal_lines l
            )
        );
    """)

    record("Synthetic customer funded through balanced posting")

    gmt = reservation(customer, "GMT", "700.0000")

    assert reserve(gmt).stdout.strip() == "ACTIVE"

    expect_state(customer, "700", initial_version + 1)

    record("RES-01: GMT reservation accepted")

    excessive = reservation(customer, "WIRE", "600.0000")

    reject_unchanged(
        reserve, excessive, "Insufficient available funds"
    )

    record("RES-02: Wire over-reservation rejected")

    wire = reservation(customer, "WIRE", "300.0000")

    assert reserve(wire).stdout.strip() == "ACTIVE"

    expect_state(customer, "1000", initial_version + 2)

    record("RES-03: Wire remaining funds reserved")
    record("RES-04: Exact zero available balance")

    before = snapshot()

    assert reserve(gmt).stdout.strip() == "ACTIVE"
    assert reserve(wire).stdout.strip() == "ACTIVE"
    assert snapshot() == before

    record("RES-05: Identical reservation replay is idempotent")

    reject_unchanged(
        reserve,
        dict(gmt, amount="699.0000"),
        "Reservation operation conflict"
    )

    record("RES-06: Conflicting operation replay rejected")

    reject_unchanged(
        reserve,
        dict(
            gmt,
            reservation_id=new_id(),
            operation_id=new_id()
        ),
        "Reservation identity conflict"
    )

    record("RES-07: Duplicate product transaction rejected")

    assert release(gmt).stdout.strip() == "RELEASED"

    expect_state(customer, "300", initial_version + 3)

    record("RES-08: GMT funds restored")

    before = snapshot()

    assert release(gmt).stdout.strip() == "RELEASED"
    assert snapshot() == before

    record("RES-09: Duplicate release is idempotent")

    assert reserve(gmt).stdout.strip() == "RELEASED"
    assert snapshot() == before

    record("RES-10: Released reservation cannot reactivate")

    reject_unchanged(
        release,
        dict(wire, transaction_id=new_id()),
        "Release identity conflict"
    )

    assert release(wire).stdout.strip() == "RELEASED"

    expect_state(customer, "0", initial_version + 4)

    record("Wire reservation released")

    for amount in (
        "0", "-1", "0.00001", "NaN",
        "Infinity", "-Infinity", "10000000000000000"
    ):
        reject_unchanged(
            reserve,
            reservation(customer, "GMT", amount),
            "Invalid reservation input"
        )

    reject_unchanged(
        reserve,
        dict(
            reservation(customer, "GMT", "1"),
            currency="cad"
        ),
        "Invalid reservation input"
    )

    reject_unchanged(
        reserve,
        dict(
            reservation(customer, "GMT", "1"),
            currency="USD"
        ),
        "Account ineligible for reservation"
    )

    record("RES-12: Invalid monetary and currency inputs rejected")

    reject_unchanged(
        reserve,
        reservation(settlement, "GMT", "1"),
        "Account ineligible for reservation"
    )

    query("""
        UPDATE public.accounts
        SET status = 'BLOCKED'
        WHERE account_id = :'account_id'::uuid;
    """, customer)

    reject_unchanged(
        reserve,
        reservation(customer, "GMT", "1"),
        "Account ineligible for reservation"
    )

    query("""
        UPDATE public.accounts
        SET status = 'ACTIVE'
        WHERE account_id = :'account_id'::uuid;
    """, customer)

    record("RES-13: Ineligible accounts rejected")

    precise = reservation(customer, "WIRE", "0.1234")

    assert reserve(precise).stdout.strip() == "ACTIVE"

    expect_state(customer, "0.1234", initial_version + 5)

    assert release(precise).stdout.strip() == "RELEASED"

    expect_state(customer, "0", initial_version + 6)

    record("Exact four-decimal reservation precision preserved")

    assert scalar("""
        SELECT count(*)
        FROM public.reservations
        WHERE status = 'RELEASED'
          AND resolved_at IS NOT NULL;
    """) == "3"

    assert scalar("""
        SELECT count(*)
        FROM public.reservations
        WHERE status = 'ACTIVE';
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM public.account_balances b
        WHERE b.reserved_balance <> COALESCE((
            SELECT sum(r.amount)
            FROM public.reservations r
            WHERE r.account_id = b.account_id
              AND r.status = 'ACTIVE'
        ), 0);
    """) == "0"

    record("Reservation and balance reconciliation")

    final_books = scalar("""
        SELECT jsonb_build_object(
            'journals', (
                SELECT jsonb_agg(to_jsonb(j) ORDER BY journal_id)
                FROM public.journals j
            ),
            'lines', (
                SELECT jsonb_agg(
                    to_jsonb(l) ORDER BY journal_id, line_number
                )
                FROM public.journal_lines l
            )
        );
    """)

    assert final_books == opening_books

    assert scalar("""
        SELECT count(*) FROM public.outbox_events;
    """) == "0"

    assert posting.balance(
        settlement["account_id"]
    ) == Decimal("1000")

    record("RES-18: Original financial books unchanged")

    print("=== FINAL RESERVATION FINANCIAL STATE ===")

    print(json.dumps({
        "currency": "CAD",
        "posted_balance": str(state(customer)[0]),
        "reserved_balance": str(state(customer)[1]),
        "available_balance": str(state(customer)[2]),
        "released_reservations": 3,
        "additional_journals": 0,
        "additional_journal_lines": 0,
        "outbox_events": 0,
        "reservation_balance_discrepancies": 0
    }, indent=2))



def validate_resilience():
    import concurrent.futures

    customer = posting.account("CUSTOMER")
    settlement = posting.account("SETTLEMENT")

    posting.create_account(customer)
    posting.create_account(settlement)

    posting.post_opening(
        posting.posting(customer, settlement, "1000.0000")
    )

    initial_version = state(customer)[3]

    signatures = (
        "public.reserve_funds(uuid,uuid,uuid,text,uuid,text,numeric)",
        "public.release_reservation(uuid,uuid,text,uuid)",
    )

    for signature in signatures:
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
        SELECT public.reserve_funds(
            NULL::uuid, NULL::uuid, NULL::uuid,
            'GMT', NULL::uuid, 'CAD', 1
        );
        """,
        "permission denied"
    )

    base.denied(
        DATABASE, "ledger_app",
        """
        SELECT public.release_reservation(
            NULL::uuid, NULL::uuid, 'GMT', NULL::uuid
        );
        """,
        "permission denied"
    )

    assert snapshot() == before

    record("RES-14: Owner-only execution authorization enforced")

    request = reservation(customer, "GMT", "250.0000")

    query("""
        CREATE FUNCTION public.test_reservation_failure()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $test$
        BEGIN
            RAISE EXCEPTION 'Injected reservation balance failure';
        END;
        $test$;

        CREATE TRIGGER test_reservation_failure
        BEFORE UPDATE ON public.account_balances
        FOR EACH ROW
        EXECUTE FUNCTION public.test_reservation_failure();
    """)

    try:
        reject_unchanged(
            reserve, request,
            "Injected reservation balance failure"
        )
    finally:
        query("""
            DROP TRIGGER test_reservation_failure
                ON public.account_balances;

            DROP FUNCTION public.test_reservation_failure();
        """)

    expect_state(customer, "0", initial_version)

    assert reserve(request).stdout.strip() == "ACTIVE"

    expect_state(customer, "250", initial_version + 1)

    record("RES-15: Reservation rollback and successful retry")

    query("""
        CREATE FUNCTION public.test_release_failure()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $test$
        BEGIN
            RAISE EXCEPTION 'Injected release balance failure';
        END;
        $test$;

        CREATE TRIGGER test_release_failure
        BEFORE UPDATE ON public.account_balances
        FOR EACH ROW
        EXECUTE FUNCTION public.test_release_failure();
    """)

    try:
        reject_unchanged(
            release, request,
            "Injected release balance failure"
        )
    finally:
        query("""
            DROP TRIGGER test_release_failure
                ON public.account_balances;

            DROP FUNCTION public.test_release_failure();
        """)

    expect_state(customer, "250", initial_version + 1)

    assert release(request).stdout.strip() == "RELEASED"

    expect_state(customer, "0", initial_version + 2)

    record("RES-16: Release rollback and successful retry")

    consumed = reservation(customer, "WIRE", "100.0000")

    assert reserve(consumed).stdout.strip() == "ACTIVE"

    query("""
        BEGIN;

        UPDATE public.reservations
        SET status = 'CONSUMED',
            resolved_at = clock_timestamp()
        WHERE reservation_id = :'reservation_id'::uuid;

        UPDATE public.account_balances
        SET reserved_balance = reserved_balance - 100,
            version = version + 1,
            updated_at = clock_timestamp()
        WHERE account_id = :'account_id'::uuid;

        COMMIT;
    """, consumed)

    reject_unchanged(
        release, consumed,
        "Reservation cannot be released"
    )

    before = snapshot()

    assert reserve(consumed).stdout.strip() == "CONSUMED"
    assert snapshot() == before

    record("RES-11: Consumed-state protection using synthetic fixture")

    contended = reservation(customer, "GMT", "100.0000")

    before = snapshot()

    def hold_lock():
        return query("""
            SET application_name = 'wbs00603-lock-holder';

            BEGIN;

            SELECT account_id
            FROM public.accounts
            WHERE account_id = :'account_id'::uuid
            FOR UPDATE;

            SELECT pg_sleep(5);

            ROLLBACK;
        """, customer)

    with concurrent.futures.ThreadPoolExecutor(
        max_workers=1
    ) as executor:
        holder = executor.submit(hold_lock)

        deadline = time.monotonic() + 4

        while time.monotonic() < deadline:
            locked = scalar("""
                SELECT count(*)
                FROM pg_stat_activity
                WHERE application_name = 'wbs00603-lock-holder'
                  AND wait_event = 'PgSleep';
            """)

            if locked == "1":
                break

            time.sleep(0.05)
        else:
            raise RuntimeError(
                "Could not confirm lock-holder readiness"
            )

        started = time.monotonic()

        result = query(r"""
            \set VERBOSITY verbose

            SELECT public.reserve_funds(
                :'reservation_id'::uuid,
                :'operation_id'::uuid,
                :'transaction_id'::uuid,
                :'product',
                :'account_id'::uuid,
                :'currency',
                :'amount'::numeric
            );
        """, contended, check=False)

        elapsed = time.monotonic() - started

        rejected(result, "55P03")

        assert "Insufficient available funds" not in result.stderr
        assert elapsed < 5, elapsed
        assert not holder.done(), "Lock holder ended prematurely"

        print(
            "Observed lock-timeout wall-clock duration:",
            round(elapsed * 1000, 2),
            "ms"
        )

        holder.result(timeout=15)

    assert snapshot() == before

    assert reserve(contended).stdout.strip() == "ACTIVE"
    assert release(contended).stdout.strip() == "RELEASED"

    record("RES-17: Technical lock timeout and controlled retry")

    assert state(customer)[0] == Decimal("1000")
    assert state(customer)[1] == Decimal("0")

    assert scalar("""
        SELECT count(*)
        FROM public.account_balances b
        WHERE b.reserved_balance <> COALESCE((
            SELECT sum(r.amount)
            FROM public.reservations r
            WHERE r.account_id = b.account_id
              AND r.status = 'ACTIVE'
        ), 0);
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM public.reservations
        WHERE status = 'ACTIVE';
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM pg_trigger
        WHERE tgname IN (
            'test_reservation_failure',
            'test_release_failure'
        );
    """) == "0"

    assert scalar("""
        SELECT count(*)
        FROM pg_proc
        WHERE proname IN (
            'test_reservation_failure',
            'test_release_failure'
        );
    """) == "0"

    assert scalar("""
        SELECT count(*) FROM public.journals;
    """) == "2"

    assert scalar("""
        SELECT count(*) FROM public.journal_lines;
    """) == "4"

    assert scalar("""
        SELECT count(*) FROM public.outbox_events;
    """) == "0"

    record("Extended reservation integrity reconciliation")
    record("Temporary fault injection removed")

    print("=== EXTENDED RESERVATION RESULTS ===")

    print(json.dumps({
        "posted_balance": str(state(customer)[0]),
        "reserved_balance": str(state(customer)[1]),
        "available_balance": str(state(customer)[2]),
        "lock_timeout_sqlstate": "55P03",
        "reservation_balance_discrepancies": 0,
        "additional_reservation_journals": 0,
        "synthetic_consumed_fixture": True
    }, indent=2))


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
            prefix="wbs00603-res-secret-"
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

            assert "APPLIED: V003__ledger_reservations.sql" in result.stdout

            query((directory / "permissions.sql").read_text())

            record("Ledger migrations and permission policy applied")

            validate_reservations()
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
        "activity": "WBS-006.03",
        "validation": "financial-reservations",
        "checks_passed": len(base.CHECKS),
        "status": "PASS",
        "publication_authorized": False,
        "deployment_authorized": False
    }, indent=2))



if __name__ == "__main__":
    main()
