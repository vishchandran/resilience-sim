"""WBS-006.05 concurrent ledger financial validation."""

import concurrent.futures
import importlib.util
import json
import secrets
import statistics
import threading
import time
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "commitment_validation",
    Path(__file__).with_name("validate-ledger-commitments.py"),
)
com = importlib.util.module_from_spec(spec)
spec.loader.exec_module(com)

res = com.res
posting = com.posting
base = com.base
query = com.query
scalar = com.scalar
record = com.record

suffix = secrets.token_hex(5)
base.CONTAINER = f"wbs00605-con-{suffix}"
base.VOLUME = f"wbs00605-con-data-{suffix}"

MEASUREMENTS = []


def parallel(operations):
    barrier = threading.Barrier(len(operations))

    def execute(operation, request):
        barrier.wait(timeout=15)
        started = time.perf_counter()
        result = operation(request, check=False)
        elapsed = (time.perf_counter() - started) * 1000
        return result, elapsed

    with concurrent.futures.ThreadPoolExecutor(
        max_workers=len(operations)
    ) as executor:
        futures = [
            executor.submit(execute, operation, request)
            for operation, request in operations
        ]
        results = [future.result(timeout=30) for future in futures]

    for result, elapsed in results:
        MEASUREMENTS.append(elapsed)
        print(json.dumps({
            "returncode": result.returncode,
            "result": result.stdout.strip(),
            "client_elapsed_ms": round(elapsed, 3),
            "error": result.stderr.strip(),
        }))

    return [result for result, _ in results]


def fixture(amount="1000.0000"):
    customer = posting.account("CUSTOMER")
    settlement = posting.account("SETTLEMENT")
    gmt = posting.account("CLEARING", product="GMT")
    wire = posting.account("CLEARING", product="WIRE")

    for account in (customer, settlement, gmt, wire):
        posting.create_account(account)

    posting.post_opening(
        posting.posting(customer, settlement, amount)
    )

    return customer, settlement, gmt, wire


def validate_concurrent_reservations():
    customer, _, _, _ = fixture()

    gmt = res.reservation(customer, "GMT", "700.0000")
    wire = res.reservation(customer, "WIRE", "600.0000")

    before = com.count_records()

    results = parallel([
        (res.reserve, gmt),
        (res.reserve, wire),
    ])

    successes = [
        index for index, result in enumerate(results)
        if result.returncode == 0
    ]

    assert len(successes) == 1, results

    winner = successes[0]
    loser = 1 - winner

    assert results[winner].stdout.strip() == "ACTIVE"
    assert "Insufficient available funds" in results[loser].stderr

    amount = "700" if winner == 0 else "600"

    com.expect_state(customer, "1000", amount, 2)

    assert com.count_records() == before

    print("Winning product:", ("GMT", "WIRE")[winner])

    assert res.release(
        (gmt, wire)[winner]
    ).stdout.strip() == "RELEASED"

    com.expect_state(customer, "1000", "0", 3)

    record("CON-01: Concurrent oversubscription prevented")

    customer, _, _, _ = fixture()

    gmt = res.reservation(customer, "GMT", "700.0000")
    wire = res.reservation(customer, "WIRE", "300.0000")

    results = parallel([
        (res.reserve, gmt),
        (res.reserve, wire),
    ])

    assert all(
        result.returncode == 0
        and result.stdout.strip() == "ACTIVE"
        for result in results
    )

    com.expect_state(customer, "1000", "1000", 3)

    for request in (gmt, wire):
        assert res.release(request).stdout.strip() == "RELEASED"

    com.expect_state(customer, "1000", "0", 5)

    record("CON-02: Concurrent exact-balance reservations")

    customer, _, _, _ = fixture()

    request = res.reservation(customer, "GMT", "250.1234")

    results = parallel([
        (res.reserve, request),
        (res.reserve, request),
    ])

    assert all(
        result.returncode == 0
        and result.stdout.strip() == "ACTIVE"
        for result in results
    )

    com.expect_state(customer, "1000", "250.1234", 2)

    assert scalar("""
        SELECT count(*)
        FROM public.reservations
        WHERE reservation_id = :'reservation_id'::uuid;
    """, request) == "1"

    assert res.release(request).stdout.strip() == "RELEASED"

    record("CON-03: Concurrent reservation replay is idempotent")

    customer, _, _, _ = fixture()

    request = res.reservation(customer, "WIRE", "200.0000")
    conflicting = {**request, "amount": "300.0000"}

    results = parallel([
        (res.reserve, request),
        (res.reserve, conflicting),
    ])

    successes = [
        index for index, result in enumerate(results)
        if result.returncode == 0
    ]

    assert len(successes) == 1
    winner = successes[0]

    assert "Reservation operation conflict" in (
        results[1 - winner].stderr
    )

    accepted = (request, conflicting)[winner]

    com.expect_state(
        customer, "1000", accepted["amount"], 2
    )

    assert res.release(accepted).stdout.strip() == "RELEASED"

    record("CON-04: Concurrent conflicting replay rejected")


def validate_reconciliation():
    checks = {
        "Negative available balances": """
            SELECT count(*)
            FROM public.account_balances b
            JOIN public.accounts a USING (account_id)
            WHERE a.account_type = 'CUSTOMER'
              AND b.posted_balance - b.reserved_balance < 0;
        """,
        "Reservation balance discrepancies": """
            SELECT count(*)
            FROM public.account_balances b
            WHERE b.reserved_balance <> (
                SELECT COALESCE(sum(r.amount), 0)
                FROM public.reservations r
                WHERE r.account_id = b.account_id
                  AND r.status = 'ACTIVE'
            );
        """,
        "Residual active reservations": """
            SELECT count(*)
            FROM public.reservations
            WHERE status = 'ACTIVE';
        """,
        "Unbalanced journals": """
            SELECT count(*) FROM (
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
        """,
        "Duplicate debit commitments": """
            SELECT count(*) FROM (
                SELECT product, transaction_id
                FROM public.journals
                WHERE posting_type = 'DEBIT_COMMITMENT'
                GROUP BY product, transaction_id
                HAVING count(*) > 1
            ) duplicates;
        """,
    }

    for name, statement in checks.items():
        actual = scalar(statement)
        assert actual == "0", (name, actual)
        print(f"PASS: {name} = {actual}")

    record("Financial reconciliation passed")



def expect_record_delta(before, journals, lines, events):
    expected = tuple(
        a + b for a, b in zip(
            before, (journals, lines, events)
        )
    )
    actual = com.count_records()
    assert actual == expected, (actual, expected)


def expect_success(result, expected):
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == expected, result.stdout


def expect_rejection(result, message):
    assert result.returncode != 0, result.stdout
    assert message in result.stderr, result.stderr


def expect_balance(account, amount):
    from decimal import Decimal

    actual = posting.balance(account["account_id"])
    assert actual == Decimal(amount), (actual, amount)


def validate_concurrent_commitments():
    customer, settlement, gmt, wire = fixture()

    request = res.reservation(customer, "GMT", "250.1234")
    expect_success(res.reserve(request), "ACTIVE")

    operation = com.commitment(request, gmt)
    before = com.count_records()

    results = parallel([
        (com.commit, operation),
        (com.commit, operation),
    ])

    for result in results:
        expect_success(result, operation["journal_id"])

    com.expect_state(customer, "749.8766", "0", 3)
    com.expect_commitment(operation, "250.1234")

    expect_balance(gmt, "250.1234")
    expect_balance(wire, "0")
    expect_balance(settlement, "1000")
    expect_record_delta(before, 1, 2, 1)

    record("CON-05: Concurrent commitment replay is idempotent")

    customer, settlement, gmt, wire = fixture()

    gmt_hold = res.reservation(customer, "GMT", "700")
    wire_hold = res.reservation(customer, "WIRE", "200")

    for request in (gmt_hold, wire_hold):
        expect_success(res.reserve(request), "ACTIVE")

    com.expect_state(customer, "1000", "900", 3)

    gmt_commit = com.commitment(gmt_hold, gmt)
    wire_commit = com.commitment(wire_hold, wire)

    before = com.count_records()

    results = parallel([
        (com.commit, gmt_commit),
        (com.commit, wire_commit),
    ])

    expect_success(results[0], gmt_commit["journal_id"])
    expect_success(results[1], wire_commit["journal_id"])

    com.expect_state(customer, "100", "0", 5)

    com.expect_commitment(gmt_commit, "700")
    com.expect_commitment(wire_commit, "200")

    expect_balance(gmt, "700")
    expect_balance(wire, "200")
    expect_balance(settlement, "1000")
    expect_record_delta(before, 2, 4, 2)

    record("CON-06: Concurrent distinct commitments reconciled")


def validate_terminal_races():
    customer, settlement, gmt, wire = fixture()

    request = res.reservation(customer, "GMT", "300")
    expect_success(res.reserve(request), "ACTIVE")

    operation = com.commitment(request, gmt)
    before = com.count_records()

    committed, released = parallel([
        (com.commit, operation),
        (res.release, request),
    ])

    successes = sum(
        result.returncode == 0
        for result in (committed, released)
    )

    assert successes == 1, successes

    if committed.returncode == 0:
        expect_success(committed, operation["journal_id"])
        expect_rejection(
            released, "Reservation cannot be released"
        )

        assert com.reservation_status(request) == "CONSUMED"

        com.expect_state(customer, "700", "0", 3)
        com.expect_commitment(operation, "300")
        expect_balance(gmt, "300")
        expect_record_delta(before, 1, 2, 1)

        print("CON-07 terminal winner: COMMITMENT")

    else:
        expect_success(released, "RELEASED")
        expect_rejection(
            committed, "Reservation cannot be committed"
        )

        assert com.reservation_status(request) == "RELEASED"

        com.expect_state(customer, "1000", "0", 3)
        expect_balance(gmt, "0")
        expect_record_delta(before, 0, 0, 0)

        print("CON-07 terminal winner: RELEASE")

    expect_balance(wire, "0")
    expect_balance(settlement, "1000")

    record("CON-07: Exactly one terminal transition")

    customer, settlement, gmt, wire = fixture()

    request = res.reservation(customer, "WIRE", "400")
    expect_success(res.reserve(request), "ACTIVE")

    before = com.count_records()

    results = parallel([
        (res.release, request),
        (res.release, request),
    ])

    for result in results:
        expect_success(result, "RELEASED")

    assert com.reservation_status(request) == "RELEASED"

    com.expect_state(customer, "1000", "0", 3)
    expect_balance(settlement, "1000")
    expect_balance(gmt, "0")
    expect_balance(wire, "0")
    expect_record_delta(before, 0, 0, 0)

    record("CON-08: Concurrent duplicate release is idempotent")


def with_account_lock(account, action):
    lock_name = "wbs00605-lock-" + secrets.token_hex(5)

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
            "account_id": account["account_id"],
        })

    def lock_ready():
        return scalar("""
            SELECT count(*)
            FROM pg_stat_activity
            WHERE application_name = :'lock_name'
              AND wait_event = 'PgSleep';
        """, {"lock_name": lock_name}) == "1"

    with concurrent.futures.ThreadPoolExecutor(
        max_workers=1
    ) as executor:
        holder = executor.submit(hold_lock)

        deadline = time.monotonic() + 4

        while time.monotonic() < deadline:
            if lock_ready():
                break

            if holder.done():
                holder.result()
                raise RuntimeError("Lock holder exited early")

            time.sleep(0.05)
        else:
            raise RuntimeError("Lock holder readiness timeout")

        print("PASS: Database lock holder readiness confirmed")

        action()

        assert not holder.done(), "Lock holder exited prematurely"
        assert lock_ready(), "Lock holder no longer sleeping"

        holder.result(timeout=15)


def validate_independent_accounts():
    locked, _, _, _ = fixture()
    independent, settlement, gmt, wire = fixture()

    request = res.reservation(
        independent, "WIRE", "350"
    )

    locked_before = res.state(locked)
    before = com.count_records()

    def action():
        started = time.perf_counter()

        expect_success(res.reserve(request), "ACTIVE")

        elapsed = (time.perf_counter() - started) * 1000

        print(
            "Independent account client latency:",
            round(elapsed, 3), "ms"
        )

        com.expect_state(independent, "1000", "350", 2)
        assert res.state(locked) == locked_before

    with_account_lock(locked, action)

    expect_success(res.release(request), "RELEASED")

    com.expect_state(independent, "1000", "0", 3)
    assert res.state(locked) == locked_before

    expect_balance(settlement, "1000")
    expect_balance(gmt, "0")
    expect_balance(wire, "0")
    expect_record_delta(before, 0, 0, 0)

    record("CON-09: Independent account progressed during held lock")


def validate_release_contention():
    customer, settlement, gmt, wire = fixture()

    request = res.reservation(customer, "GMT", "250")
    expect_success(res.reserve(request), "ACTIVE")

    before = res.snapshot()
    counts = com.count_records()

    def action():
        started = time.perf_counter()

        result = query(r"""
            \set VERBOSITY verbose

            SELECT public.release_reservation(
                :'reservation_id'::uuid,
                :'transaction_id'::uuid,
                :'product',
                :'account_id'::uuid
            );
        """, request, check=False)

        elapsed = (time.perf_counter() - started) * 1000

        expect_rejection(result, "55P03")

        assert "insufficient" not in result.stderr.lower()
        assert res.snapshot() == before

        print(json.dumps({
            "scenario": "CON-10",
            "sqlstate": "55P03",
            "configured_per_lock_timeout_ms": 500,
            "client_elapsed_ms": round(elapsed, 3),
            "financial_mutation": False,
        }))

    with_account_lock(customer, action)

    assert res.snapshot() == before
    assert com.reservation_status(request) == "ACTIVE"

    com.expect_state(customer, "1000", "250", 2)

    expect_success(res.release(request), "RELEASED")

    com.expect_state(customer, "1000", "0", 3)
    assert com.reservation_status(request) == "RELEASED"

    expect_balance(settlement, "1000")
    expect_balance(gmt, "0")
    expect_balance(wire, "0")
    expect_record_delta(counts, 0, 0, 0)

    record("CON-10: Release timeout preserved funds and retry succeeded")


def validate_commitment_reconciliation():
    checks = {
        "Commitment journal without two lines": """
            SELECT count(*)
            FROM public.journals j
            WHERE j.posting_type = 'DEBIT_COMMITMENT'
              AND (
                  SELECT count(*)
                  FROM public.journal_lines l
                  WHERE l.journal_id = j.journal_id
              ) <> 2;
        """,
        "Commitment journal without exactly one outbox event": """
            SELECT count(*)
            FROM public.journals j
            WHERE j.posting_type = 'DEBIT_COMMITMENT'
              AND (
                  SELECT count(*)
                  FROM public.outbox_events e
                  WHERE e.event_type = 'ledger.debit_committed.v1'
                    AND e.payload->>'journal_id' = j.journal_id::text
              ) <> 1;
        """,
        "Consumed reservation without commitment": """
            SELECT count(*)
            FROM public.reservations r
            WHERE r.status = 'CONSUMED'
              AND (
                  SELECT count(*)
                  FROM public.journals j
                  WHERE j.product = r.product
                    AND j.transaction_id = r.transaction_id
                    AND j.posting_type = 'DEBIT_COMMITMENT'
              ) <> 1;
        """,
        "Released reservation with commitment": """
            SELECT count(*)
            FROM public.reservations r
            JOIN public.journals j
              ON j.product = r.product
             AND j.transaction_id = r.transaction_id
            WHERE r.status = 'RELEASED'
              AND j.posting_type = 'DEBIT_COMMITMENT';
        """,
        "Orphan commitment outbox event": """
            SELECT count(*)
            FROM public.outbox_events e
            WHERE e.event_type = 'ledger.debit_committed.v1'
              AND NOT EXISTS (
                  SELECT 1
                  FROM public.journals j
                  WHERE j.journal_id::text =
                      e.payload->>'journal_id'
                    AND j.posting_type = 'DEBIT_COMMITMENT'
              );
        """,
    }

    for name, statement in checks.items():
        actual = scalar(statement)
        assert actual == "0", (name, actual)
        print(f"PASS: {name} = {actual}")

    record("Commitment and outbox reconciliation passed")



def percentile(values, fraction):
    import math

    ordered = sorted(values)
    assert ordered

    index = max(
        0, math.ceil(len(ordered) * fraction) - 1
    )

    return round(ordered[index], 3)


def runtime_sample(label):
    import subprocess

    result = subprocess.run(
        [
            "docker", "stats", "--no-stream",
            "--format", "{{json .}}",
            base.CONTAINER,
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    )

    sample = json.loads(result.stdout.strip())

    print(json.dumps({
        "resource_sample": label,
        "cpu": sample["CPUPerc"],
        "memory": sample["MemUsage"],
        "memory_percent": sample["MemPerc"],
        "pids": sample["PIDs"],
    }))


def validate_mixed_workload():
    from decimal import Decimal

    rounds = 20

    winners = {"GMT": 0, "WIRE": 0}
    business_rejections = 0

    start_index = len(MEASUREMENTS)
    started = time.perf_counter()

    customer, settlement, gmt, wire = fixture()

    initial_counts = com.count_records()

    runtime_sample("mixed-workload-before")

    for number in range(1, rounds + 1):
        gmt_hold = res.reservation(
            customer, "GMT", "700"
        )

        wire_hold = res.reservation(
            customer, "WIRE", "700"
        )

        requests = (gmt_hold, wire_hold)

        results = parallel([
            (res.reserve, gmt_hold),
            (res.reserve, wire_hold),
        ])

        successes = [
            index
            for index, result in enumerate(results)
            if result.returncode == 0
        ]

        assert len(successes) == 1, results

        winner = successes[0]
        loser = 1 - winner

        expect_success(results[winner], "ACTIVE")

        expect_rejection(
            results[loser],
            "Insufficient available funds"
        )

        winners[("GMT", "WIRE")[winner]] += 1
        business_rejections += 1

        com.expect_state(
            customer, "1000", "700", number * 2
        )

        expect_success(
            res.release(requests[winner]),
            "RELEASED"
        )

        com.expect_state(
            customer, "1000", "0", number * 2 + 1
        )

        print(
            "PASS: Mixed reservation round",
            number,
            "winner:",
            ("GMT", "WIRE")[winner]
        )

        if number in (5, 10, 15, 20):
            runtime_sample(f"mixed-round-{number}")

    expect_record_delta(initial_counts, 0, 0, 0)

    expect_balance(settlement, "1000")
    expect_balance(gmt, "0")
    expect_balance(wire, "0")

    elapsed = time.perf_counter() - started

    samples = MEASUREMENTS[start_index:]

    assert len(samples) == rounds * 2
    assert sum(winners.values()) == rounds
    assert business_rejections == rounds

    print(json.dumps({
        "workload": "repeated-shared-funds-competition",
        "rounds": rounds,
        "reservation_requests": len(samples),
        "successful_reservations": rounds,
        "business_rejections": business_rejections,
        "technical_timeouts": 0,
        "winner_distribution": winners,
        "client_p50_ms": percentile(samples, 0.50),
        "client_p95_ms": percentile(samples, 0.95),
        "client_p99_ms": percentile(samples, 0.99),
        "client_max_ms": round(max(samples), 3),
        "workload_elapsed_seconds": round(elapsed, 3),
        "includes_setup_and_reconciliation": True,
        "production_performance_certified": False,
    }, indent=2))

    print("=== SHARED CLEARING ACCOUNT CONTENTION ===")

    customers = []
    settlements = []

    shared_clearing = posting.account(
        "CLEARING", product="GMT"
    )

    posting.create_account(shared_clearing)

    for _ in range(4):
        customer, settlement, _, _ = fixture()

        customers.append(customer)
        settlements.append(settlement)

    holds = [
        res.reservation(customer, "GMT", "125.1234")
        for customer in customers
    ]

    for hold in holds:
        expect_success(res.reserve(hold), "ACTIVE")

    commitments = [
        com.commitment(hold, shared_clearing)
        for hold in holds
    ]

    before = com.count_records()

    results = parallel([
        (com.commit, operation)
        for operation in commitments
    ])

    for customer, settlement, operation, result in zip(
        customers, settlements, commitments, results
    ):
        expect_success(
            result, operation["journal_id"]
        )

        com.expect_state(
            customer, "874.8766", "0", 3
        )

        com.expect_commitment(
            operation, "125.1234"
        )

        expect_balance(settlement, "1000")

    expected_clearing = Decimal("125.1234") * 4

    expect_balance(
        shared_clearing, str(expected_clearing)
    )

    expect_record_delta(before, 4, 8, 4)

    print(
        "PASS: Four independent customers committed",
        "to shared clearing:",
        expected_clearing
    )

    runtime_sample("shared-clearing-after")

    record(
        "CON-11: Repeated mixed-product and "
        "shared-clearing workload reconciled"
    )


def validate_release_winning_transition():
    customer, settlement, gmt, wire = fixture()

    request = res.reservation(
        customer, "WIRE", "300"
    )

    expect_success(res.reserve(request), "ACTIVE")

    operation = com.commitment(request, wire)
    before = com.count_records()

    expect_success(
        res.release(request), "RELEASED"
    )

    released_snapshot = res.snapshot()

    results = parallel([
        (com.commit, operation),
        (res.release, request),
    ])

    expect_rejection(
        results[0],
        "Reservation cannot be committed"
    )

    expect_success(results[1], "RELEASED")

    assert res.snapshot() == released_snapshot

    assert com.reservation_status(
        request
    ) == "RELEASED"

    com.expect_state(customer, "1000", "0", 3)

    expect_balance(settlement, "1000")
    expect_balance(gmt, "0")
    expect_balance(wire, "0")

    expect_record_delta(before, 0, 0, 0)

    print(
        "PASS: Controlled release-first terminal "
        "ordering preserved financial integrity"
    )


def validate_final_reconciliation():
    validate_reconciliation()
    validate_commitment_reconciliation()

    checks = {
        "Customer balance versus journal discrepancy": """
            SELECT count(*)
            FROM public.account_balances b
            JOIN public.accounts a USING (account_id)
            WHERE a.account_type = 'CUSTOMER'
              AND b.posted_balance <> (
                  SELECT COALESCE(sum(
                      CASE l.direction
                          WHEN 'CREDIT' THEN l.amount
                          ELSE -l.amount
                      END
                  ), 0)
                  FROM public.journal_lines l
                  WHERE l.account_id = b.account_id
              );
        """,
        "Clearing balance versus journal discrepancy": """
            SELECT count(*)
            FROM public.account_balances b
            JOIN public.accounts a USING (account_id)
            WHERE a.account_type = 'CLEARING'
              AND b.posted_balance <> (
                  SELECT COALESCE(sum(
                      CASE l.direction
                          WHEN 'CREDIT' THEN l.amount
                          ELSE -l.amount
                      END
                  ), 0)
                  FROM public.journal_lines l
                  WHERE l.account_id = b.account_id
              );
        """,
        "Commitment event unexpectedly published": """
            SELECT count(*)
            FROM public.outbox_events
            WHERE event_type = 'ledger.debit_committed.v1'
              AND (
                  published_at IS NOT NULL
                  OR attempt_count <> 0
              );
        """,
    }

    for name, statement in checks.items():
        actual = scalar(statement)

        assert actual == "0", (name, actual)

        print(f"PASS: {name} = {actual}")

    print(
        "Final journal, line and event counts:",
        com.count_records()
    )

    record("CON-12: Final financial reconciliation")


def validate():
    validate_concurrent_reservations()
    validate_concurrent_commitments()
    validate_terminal_races()
    validate_independent_accounts()
    validate_release_contention()
    validate_mixed_workload()
    validate_release_winning_transition()
    validate_final_reconciliation()

    print(json.dumps({
        "activity": "WBS-006.05",
        "concurrent_calls": len(MEASUREMENTS),
        "client_latency_median_ms": round(
            statistics.median(MEASUREMENTS), 3
        ),
        "client_latency_max_ms": round(
            max(MEASUREMENTS), 3
        ),
        "coverage": "CON-01 through CON-12",
        "production_performance_certified": False,
    }, indent=2))


def main():
    import contextlib
    import io

    com.validate_commitments = validate
    com.validate_resilience = lambda: None

    # Retain the predecessor provisioning and cleanup
    # implementation without inheriting its report identity.
    class RuntimeOutput(io.TextIOBase):
        def __init__(self, output):
            self.output = output
            self.pending = ""
            self.in_summary = False
            self.summary_lines = []

        def write(self, text):
            self.pending += text

            while "\n" in self.pending:
                line, self.pending = self.pending.split("\n", 1)

                if line == "=== ACCEPTANCE SUMMARY ===":
                    self.in_summary = True
                    continue

                if self.in_summary:
                    self.summary_lines.append(line)
                else:
                    self.output.write(line + "\n")
                    self.output.flush()

            return len(text)

        def flush(self):
            self.output.flush()

    import sys

    output = RuntimeOutput(sys.stdout)

    with contextlib.redirect_stdout(output):
        com.main()

    inherited = json.loads(
        "\n".join(output.summary_lines)
    )

    assert inherited["status"] == "PASS"
    assert inherited["publication_authorized"] is False
    assert inherited["deployment_authorized"] is False

    scenarios = {
        name.split(":", 1)[0]
        for name in base.CHECKS
        if name.startswith("CON-")
    }

    expected = {
        f"CON-{number:02d}"
        for number in range(1, 13)
    }

    assert scenarios == expected, (scenarios, expected)

    print("=== WBS-006.05 ACCEPTANCE SUMMARY ===")

    print(json.dumps({
        "activity": "WBS-006.05",
        "validation": "concurrent-ledger-financial-integrity",
        "status": "PASS",
        "scenarios_passed": sorted(scenarios),
        "scenario_count": len(scenarios),
        "checks_passed": len(base.CHECKS),
        "runtime_cleanup": "PASS",
        "financial_discrepancies": 0,
        "publication_authorized": False,
        "deployment_authorized": False,
        "independent_security_clearance": False,
        "security_risk_acceptance": False,
        "governance_publication_authorized": False,
        "production_performance_certified": False,
    }, indent=2))


if __name__ == "__main__":
    main()
