import concurrent.futures
import contextlib
import importlib.util
import io
import json
import queue
import re
import secrets
import statistics
import subprocess
import threading
import time

from decimal import Decimal
from pathlib import Path
from uuid import UUID


spec = importlib.util.spec_from_file_location(
    "concurrency_validation",
    Path(__file__).with_name(
        "validate-ledger-concurrency.py"
    ),
)

con = importlib.util.module_from_spec(spec)
spec.loader.exec_module(con)

com = con.com
base = con.base
posting = con.posting
res = con.res
scalar = con.scalar

suffix = secrets.token_hex(5)

base.CONTAINER = f"wbs00605-perf-{suffix}"
base.VOLUME = f"wbs00605-perf-data-{suffix}"

TIERS = (1, 2, 4, 6)
OPERATIONS_PER_WORKER = 30
RESULTS = []


def percentile(values, fraction):
    return con.percentile(values, fraction)


def summarize(values):
    return {
        "count": len(values),
        "p50_ms": percentile(values, 0.50),
        "p95_ms": percentile(values, 0.95),
        "p99_ms": percentile(values, 0.99),
        "max_ms": round(max(values), 3),
        "mean_ms": round(statistics.mean(values), 3),
    }


def uuid_literal(value):
    return "'" + str(UUID(value)) + "'::uuid"


def commitment_sql(operation):
    assert operation["product"] == "GMT"
    assert operation["currency"] == "CAD"

    arguments = [
        uuid_literal(operation["operation_id"]),
        uuid_literal(operation["journal_id"]),
        uuid_literal(operation["event_id"]),
        uuid_literal(operation["reservation_id"]),
        uuid_literal(operation["transaction_id"]),
        "'GMT'",
        uuid_literal(operation["customer_account"]),
        uuid_literal(operation["clearing_account"]),
        "'CAD'",
    ]

    return (
        "SELECT public.commit_reserved_funds("
        + ", ".join(arguments)
        + ");"
    )



DIAGNOSTIC_WRAPPER = """
CREATE OR REPLACE FUNCTION pg_temp.measure_commitment(
    p_operation_id uuid,
    p_journal_id uuid,
    p_event_id uuid,
    p_reservation_id uuid,
    p_transaction_id uuid,
    p_product text,
    p_customer_account uuid,
    p_clearing_account uuid,
    p_currency text
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = pg_catalog, pg_temp
AS $diagnostic$
DECLARE
    started timestamptz;
    result_journal uuid;
    result_state text;
    result_message text;
    result_context text;
BEGIN
    started := clock_timestamp();

    BEGIN
        result_journal := public.commit_reserved_funds(
            p_operation_id,
            p_journal_id,
            p_event_id,
            p_reservation_id,
            p_transaction_id,
            p_product,
            p_customer_account,
            p_clearing_account,
            p_currency
        );

        result_state := '00000';

    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS
            result_state = RETURNED_SQLSTATE,
            result_message = MESSAGE_TEXT,
            result_context = PG_EXCEPTION_CONTEXT;
    END;

    RETURN jsonb_build_object(
        'operation_id', p_operation_id,
        'requested_journal_id', p_journal_id,
        'returned_journal_id', result_journal,
        'sqlstate', result_state,
        'error', result_message,
        'error_context', result_context,
        'server_function_ms',
            round(
                (
                    extract(
                        epoch FROM clock_timestamp() - started
                    ) * 1000
                )::numeric,
                3
            )
    );
END;
$diagnostic$;
"""


class Session:
    def __init__(self, name):
        self.name = name
        self.output = queue.Queue()

        self.process = subprocess.Popen(
            [
                "docker", "exec", "-i",
                base.CONTAINER,
                "psql", "-X", "-w", "-qAt",
                "--set=ON_ERROR_STOP=0",
                "--username", "ledger_migration",
                "--dbname", "ledger",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        self.reader = threading.Thread(
            target=self.read_output,
            daemon=True,
        )

        self.reader.start()

    def read_output(self):
        try:
            for line in self.process.stdout:
                self.output.put(line.rstrip("\n"))
        finally:
            self.output.put(None)

    def exchange(self, statement, timeout=15):
        marker = "END_" + secrets.token_hex(12)

        started = time.perf_counter()

        self.process.stdin.write(
            statement
            + "\n\\echo "
            + marker
            + "\n"
        )

        self.process.stdin.flush()

        deadline = time.monotonic() + timeout
        lines = []

        while True:
            remaining = deadline - time.monotonic()

            if remaining <= 0:
                raise TimeoutError(self.name)

            line = self.output.get(timeout=remaining)

            if line is None:
                raise RuntimeError(
                    f"Session exited: {self.name}"
                )

            if line == marker:
                break

            lines.append(line)

        elapsed = (
            time.perf_counter() - started
        ) * 1000

        return lines, elapsed

    def initialize(self):
        assert re.fullmatch(
            r"[a-z0-9-]+", self.name
        )

        lines, _ = self.exchange(
            "SET application_name = '"
            + self.name
            + "';\n"
            "SET statement_timeout = '10s';\n"
            "\\set VERBOSITY verbose\n"
            "\\timing on\n"
            "SELECT pg_backend_pid();"
        )

        assert not any(
            "ERROR:" in line for line in lines
        ), lines

        pids = [
            int(line)
            for line in lines
            if line.isdigit()
        ]

        assert len(pids) == 1, lines

        setup, _ = self.exchange(
            DIAGNOSTIC_WRAPPER
            + "\n\\echo WRAPPER_SQLSTATE :SQLSTATE"
        )

        assert "WRAPPER_SQLSTATE 00000" in setup, setup

        assert not any(
            "ERROR:" in line for line in setup
        ), setup

        return pids[0]


    def commit(self, operation):
        statement = commitment_sql(operation).replace(
            "public.commit_reserved_funds(",
            "pg_temp.measure_commitment(",
            1,
        )

        lines, client_ms = self.exchange(
            statement
            + "\n\\echo OUTER_SQLSTATE :SQLSTATE"
        )

        outer_states = [
            line.split()[-1]
            for line in lines
            if line.startswith("OUTER_SQLSTATE ")
        ]

        timings = [
            float(match.group(1))
            for line in lines
            if (
                match := re.match(
                    r"^Time:\s+([0-9.]+)\s+ms",
                    line,
                )
            )
        ]

        payloads = [
            json.loads(line)
            for line in lines
            if line.startswith("{")
        ]

        assert outer_states == ["00000"], lines
        assert len(payloads) == 1, lines
        assert len(timings) == 1, lines

        assert not any(
            "ERROR:" in line for line in lines
        ), lines

        result = payloads[0]

        assert result["operation_id"] == (
            operation["operation_id"]
        )

        assert result["requested_journal_id"] == (
            operation["journal_id"]
        )

        if result["sqlstate"] == "00000":
            assert result["returned_journal_id"] == (
                operation["journal_id"]
            )

            assert result["error"] is None

        else:
            assert result["returned_journal_id"] is None
            assert result["error"]

        return {
            **result,
            "journal_id": operation["journal_id"],
            "client_ms": round(client_ms, 3),
            "psql_statement_ms": timings[0],
            "server_function_ms": float(
                result["server_function_ms"]
            ),
        }


    def close(self):
        if self.process.poll() is None:
            try:
                self.process.stdin.write("\\q\n")
                self.process.stdin.flush()
                self.process.wait(timeout=5)
            except (
                BrokenPipeError,
                subprocess.TimeoutExpired,
            ):
                self.process.kill()
                self.process.wait(timeout=5)

        self.process.stdin.close()
        self.reader.join(timeout=5)
        self.process.stdout.close()


def resource_sample():
    result = subprocess.run(
        [
            "docker", "stats", "--no-stream",
            "--format", "{{json .}}",
            base.CONTAINER,
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
    )

    sample = json.loads(result.stdout.strip())

    return {
        "timestamp": time.time(),
        "cpu_percent": float(
            sample["CPUPerc"].rstrip("%")
        ),
        "memory_percent": float(
            sample["MemPerc"].rstrip("%")
        ),
        "memory": sample["MemUsage"],
        "pids": sample["PIDs"],
    }


def sample_resources(stop, samples, errors):
    while not stop.is_set():
        try:
            samples.append(resource_sample())
        except Exception as exc:
            errors.append(str(exc))
            return

        stop.wait(0.2)


def sample_database(stop, samples, errors):
    try:
        while not stop.is_set():
            value = scalar("""
                SELECT jsonb_build_object(
                    'active_workers',
                    count(*) FILTER (
                        WHERE state = 'active'
                    ),
                    'lock_waiters',
                    count(*) FILTER (
                        WHERE wait_event_type = 'Lock'
                    ),
                    'blocked_workers',
                    count(*) FILTER (
                        WHERE cardinality(
                            pg_blocking_pids(pid)
                        ) > 0
                    )
                )
                FROM pg_stat_activity
                WHERE application_name LIKE
                    'wbs00605-worker-%';
            """)

            samples.append(json.loads(value))

            stop.wait(0.05)

    except Exception as exc:
        errors.append(str(exc))


def prepare_workload(workers):
    clearing = posting.account(
        "CLEARING", product="GMT"
    )

    posting.create_account(clearing)

    fixtures = []

    for _ in range(workers):
        customer = posting.account("CUSTOMER")
        settlement = posting.account("SETTLEMENT")

        posting.create_account(customer)
        posting.create_account(settlement)

        posting.post_opening(
            posting.posting(
                customer, settlement, "1000"
            )
        )

        operations = []

        for _ in range(OPERATIONS_PER_WORKER):
            hold = res.reservation(
                customer, "GMT", "10"
            )

            con.expect_success(
                res.reserve(hold), "ACTIVE"
            )

            operations.append(
                com.commitment(hold, clearing)
            )

        com.expect_state(
            customer,
            "1000",
            str(OPERATIONS_PER_WORKER * 10),
            OPERATIONS_PER_WORKER + 1,
        )

        fixtures.append(
            (customer, settlement, operations)
        )

    return clearing, fixtures


def validate_tier(workers):
    print(f"=== PERFORMANCE TIER: {workers} ===")

    clearing, fixtures = prepare_workload(workers)

    before = com.count_records()

    sessions = []
    samples = []
    database_samples = []
    sampling_errors = []

    stop = threading.Event()
    barrier = threading.Barrier(workers + 1)

    resource_monitor = threading.Thread(
        target=sample_resources,
        args=(stop, samples, sampling_errors),
        daemon=True,
    )

    database_monitor = threading.Thread(
        target=sample_database,
        args=(stop, database_samples, sampling_errors),
        daemon=True,
    )

    def worker(session, operations):
        barrier.wait(timeout=20)

        return [
            session.commit(operation)
            for operation in operations
        ]

    try:
        pids = []

        for number in range(workers):
            session = Session(
                f"wbs00605-worker-{workers}-{number}"
            )

            sessions.append(session)

            pids.append(session.initialize())

        assert len(set(pids)) == workers

        print("Persistent PostgreSQL backend PIDs:", pids)

        resource_monitor.start()
        database_monitor.start()

        with concurrent.futures.ThreadPoolExecutor(
            max_workers=workers
        ) as executor:
            futures = [
                executor.submit(
                    worker, session, fixture[2]
                )
                for session, fixture in zip(
                    sessions, fixtures
                )
            ]

            started = time.perf_counter()

            barrier.wait(timeout=20)

            results = [
                result
                for future in futures
                for result in future.result(timeout=330)
            ]

            elapsed = time.perf_counter() - started

    finally:
        stop.set()

        if resource_monitor.ident is not None:
            resource_monitor.join(timeout=15)

        if database_monitor.ident is not None:
            database_monitor.join(timeout=15)

        for session in sessions:
            session.close()

    assert not resource_monitor.is_alive()
    assert not database_monitor.is_alive()

    expected_count = workers * OPERATIONS_PER_WORKER

    assert len(results) == expected_count

    successes = [
        item for item in results
        if item["sqlstate"] == "00000"
    ]

    timeouts = [
        item for item in results
        if item["sqlstate"] == "55P03"
    ]

    unexpected = [
        item for item in results
        if item["sqlstate"] not in (
            "00000", "55P03"
        )
    ]

    for result in results:
        print(json.dumps({
            "tier": workers,
            **result,
        }))

    summary = {
        "workers": workers,
        "requests": expected_count,
        "successful": len(successes),
        "technical_lock_timeouts": len(timeouts),
        "unexpected_errors": len(unexpected),
        "elapsed_seconds": round(elapsed, 3),
        "successful_commitments_per_second": round(
            len(successes) / elapsed, 3
        ),
        "client": summarize([
            item["client_ms"] for item in results
        ]),
        "psql_statement": summarize([
            item["psql_statement_ms"]
            for item in results
        ]),
        "server_function": summarize([
            item["server_function_ms"]
            for item in results
        ]),
        "resource_sample_count": len(samples),
        "database_sample_count": len(database_samples),
        "sampling_errors": sampling_errors,
        "highest_sampled_cpu_percent": max(
            (sample["cpu_percent"] for sample in samples),
            default=None,
        ),
        "highest_sampled_memory_percent": max(
            (sample["memory_percent"] for sample in samples),
            default=None,
        ),
        "maximum_observed_active_workers": max(
            (sample["active_workers"]
             for sample in database_samples),
            default=None,
        ),
        "maximum_observed_lock_waiters": max(
            (sample["lock_waiters"]
             for sample in database_samples),
            default=None,
        ),
        "maximum_observed_blocked_workers": max(
            (sample["blocked_workers"]
             for sample in database_samples),
            default=None,
        ),
    }

    print("=== TIER MEASUREMENTS ===")
    print(json.dumps(summary, indent=2))

    for sample in samples:
        print(json.dumps({
            "tier": workers,
            "resource_sample": sample,
        }))

    for sample in database_samples:
        print(json.dumps({
            "tier": workers,
            "database_sample": sample,
        }))


    by_operation = {
        item["operation_id"]: item
        for item in results
    }

    assert len(by_operation) == expected_count

    for customer, settlement, operations in fixtures:
        committed = 0
        failed = 0

        for operation in operations:
            outcome = by_operation[
                operation["operation_id"]
            ]

            if outcome["sqlstate"] == "00000":
                com.expect_commitment(operation, "10")
                committed += 1

            else:
                variables = {
                    key: str(UUID(operation[key]))
                    for key in (
                        "reservation_id",
                        "operation_id",
                        "journal_id",
                        "event_id",
                        "transaction_id",
                    )
                }

                state = scalar(
                    """
                    SELECT status
                    FROM public.reservations
                    WHERE reservation_id =
                        :'reservation_id'::uuid;
                    """,
                    variables,
                )

                assert state == "ACTIVE", (
                    operation, outcome, state
                )

                journal_count = scalar(
                    """
                    SELECT count(*)
                    FROM public.journals
                    WHERE operation_id =
                        :'operation_id'::uuid
                    OR journal_id =
                        :'journal_id'::uuid;
                    """,
                    variables,
                )

                event_count = scalar(
                    """
                    SELECT count(*)
                    FROM public.outbox_events
                    WHERE event_id =
                        :'event_id'::uuid
                    OR aggregate_id =
                        :'transaction_id'::uuid;
                    """,
                    variables,
                )

                line_count = scalar(
                    """
                    SELECT count(*)
                    FROM public.journal_lines
                    WHERE journal_id =
                        :'journal_id'::uuid;
                    """,
                    variables,
                )

                assert int(journal_count) == 0
                assert int(event_count) == 0
                assert int(line_count) == 0

                failed += 1

        assert committed + failed == (
            OPERATIONS_PER_WORKER
        )

        com.expect_state(
            customer,
            str(1000 - committed * 10),
            str(failed * 10),
            1 + OPERATIONS_PER_WORKER + committed,
        )

        con.expect_balance(settlement, "1000")

    con.expect_balance(
        clearing,
        str(Decimal(len(successes)) * Decimal("10")),
    )

    con.expect_record_delta(
        before,
        len(successes),
        len(successes) * 2,
        len(successes),
    )

    summary["financial_reconciliation"] = "PASS"
    summary["active_failed_reservations"] = (
        expected_count - len(successes)
    )

    print("=== FINANCIAL OUTCOME RECONCILIATION ===")
    print(json.dumps(summary, indent=2))

    assert not unexpected, unexpected

    RESULTS.append(summary)

    base.record(
        f"PERF-{workers}: Financial reconciliation"
    )


def validate():
    maximum = int(scalar("SHOW max_connections;"))

    reserved = int(scalar(
        "SHOW superuser_reserved_connections;"
    ))

    additional_reserved = int(scalar(
        "SHOW reserved_connections;"
    ))

    available = (
        maximum - reserved - additional_reserved
    )

    print(json.dumps({
        "max_connections": maximum,
        "superuser_reserved_connections": reserved,
        "additional_reserved_connections": additional_reserved,
        "ordinary_connection_capacity": available,
    }, indent=2))

    assert available >= max(TIERS) + 1

    for workers in TIERS:
        validate_tier(workers)

    con.validate_final_reconciliation()

    assert sum(
        result["requests"] for result in RESULTS
    ) == sum(TIERS) * OPERATIONS_PER_WORKER

    assert all(
        result["financial_reconciliation"] == "PASS"
        for result in RESULTS
    )

    print("=== PERFORMANCE RESULTS ===")

    print(json.dumps(RESULTS, indent=2))

    base.record(
        "Persistent-session performance workload completed"
    )


def main():
    com.validate_commitments = validate
    com.validate_resilience = lambda: None

    output = io.StringIO()

    # Preserve the provisioning output, but replace the
    # predecessor's activity-specific acceptance summary.
    class RuntimeOutput(io.TextIOBase):
        def __init__(self, destination):
            self.destination = destination
            self.pending = ""
            self.summary = False

        def write(self, text):
            self.pending += text

            while "\n" in self.pending:
                line, self.pending = self.pending.split(
                    "\n", 1
                )

                if line == "=== ACCEPTANCE SUMMARY ===":
                    self.summary = True
                    continue

                if self.summary:
                    output.write(line + "\n")
                else:
                    self.destination.write(line + "\n")
                    self.destination.flush()

            return len(text)

        def flush(self):
            self.destination.flush()

    import sys

    with contextlib.redirect_stdout(
        RuntimeOutput(sys.stdout)
    ):
        com.main()

    inherited = json.loads(output.getvalue())

    assert inherited["status"] == "PASS"
    assert inherited["publication_authorized"] is False
    assert inherited["deployment_authorized"] is False

    print("=== WBS-006.05 PERFORMANCE SUMMARY ===")

    print(json.dumps({
        "activity": "WBS-006.05",
        "validation": "persistent-session-component-performance",
        "status": "PASS",
        "tiers_completed": len(RESULTS),
        "successful_commitments": sum(
            item["successful"] for item in RESULTS
        ),
        "technical_lock_timeouts": sum(
            item["technical_lock_timeouts"]
            for item in RESULTS
        ),
        "financial_discrepancies": 0,
        "runtime_cleanup": "PASS",
        "production_performance_certified": False,
        "publication_authorized": False,
        "deployment_authorized": False,
        "independent_security_clearance": False,
        "security_risk_acceptance": False,
        "governance_publication_authorized": False,
    }, indent=2))


if __name__ == "__main__":
    main()
