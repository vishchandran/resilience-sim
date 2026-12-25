import hashlib
import importlib.util
import json
import secrets
import subprocess
import threading
from pathlib import Path

SOURCE = Path(__file__).with_name(
    "validate-ledger-performance.py"
)

EXPECTED_SHA = (
    "8c82b6bd1e8f880e29e2f2ad556fcecaf822afc05731aefc606b6edd96b68156"
)

assert hashlib.sha256(
    SOURCE.read_bytes()
).hexdigest() == EXPECTED_SHA


def inventory():
    commands = {
        "containers": ["docker", "ps", "-aq"],
        "volumes": ["docker", "volume", "ls", "-q"],
        "networks": ["docker", "network", "ls", "-q"],
    }

    return {
        name: sorted(
            subprocess.check_output(
                command, text=True
            ).splitlines()
        )
        for name, command in commands.items()
    }


def load_harness():
    spec = importlib.util.spec_from_file_location(
        "performance_" + secrets.token_hex(5),
        SOURCE,
    )

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cpu_counters(container):
    result = subprocess.check_output(
        [
            "docker", "exec", container,
            "cat", "/sys/fs/cgroup/cpu.stat",
        ],
        text=True,
    )

    return {
        key: int(value)
        for key, value in (
            line.split()
            for line in result.splitlines()
        )
    }


def run_scenario(mode):
    perf = load_harness()
    con = perf.con
    com = perf.com
    posting = perf.posting

    perf.TIERS = (6,)
    perf.OPERATIONS_PER_WORKER = 30

    original_prepare = perf.prepare_workload
    original_balance = con.expect_balance
    original_tier = perf.validate_tier
    original_session = perf.Session

    clearing_accounts = []
    observer_sessions = []
    worker_sessions = []
    counters = {}

    def prepare(workers):
        clearing, fixtures = original_prepare(workers)

        clearing_accounts.append(clearing)

        if mode == "independent":
            for index, fixture in enumerate(fixtures):
                if index == 0:
                    continue

                account = posting.account(
                    "CLEARING", product="GMT"
                )

                posting.create_account(account)
                clearing_accounts.append(account)

                for operation in fixture[2]:
                    operation["clearing_account"] = (
                        account["account_id"]
                    )

        print("=== CLEARING DISTRIBUTION ===")
        print(json.dumps({
            "scenario": mode,
            "workers": workers,
            "clearing_accounts": len(clearing_accounts),
            "operations_per_worker": 30,
        }, indent=2))

        return clearing, fixtures

    def expect_balance(account, amount):
        if (
            mode == "independent"
            and clearing_accounts
            and account["account_id"]
            == clearing_accounts[0]["account_id"]
        ):
            expected_total = 0

            for item in clearing_accounts:
                balance = posting.balance(
                    item["account_id"]
                )

                expected_total += balance

                print(json.dumps({
                    "clearing_account": item["account_id"],
                    "balance": str(balance),
                }))

            assert expected_total == perf.Decimal(amount)

            for item in clearing_accounts:
                original_balance(item, "300")

        else:
            original_balance(account, amount)

    class MeasuredSession(original_session):
        def initialize(self):
            pid = super().initialize()

            if self.name.startswith(
                "wbs00605-worker-"
            ):
                worker_sessions.append(self)

            return pid

        def commit(self, operation):
            return super().commit(operation)

    def sample_database(stop, samples, errors):
        try:
            observer = observer_sessions[0]

            while not stop.is_set():
                lines, _ = observer.exchange("""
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

                payloads = [
                    json.loads(line)
                    for line in lines
                    if line.startswith("{")
                ]

                assert len(payloads) == 1, lines

                samples.append(payloads[0])
                stop.wait(0.05)

        except Exception as exc:
            errors.append(str(exc))

        finally:
            counters["after"] = cpu_counters(
                perf.base.CONTAINER
            )
            observer_sessions[0].close()

    def sample_resources(stop, samples, errors):
        counters["before"] = cpu_counters(
            perf.base.CONTAINER
        )

        perf_resource_monitor(
            stop, samples, errors
        )

    def validate_tier(workers):
        observer = original_session(
            "wbs00605-observer"
        )

        try:
            observer.initialize()
            observer_sessions.append(observer)

            original_tier(workers)

        finally:
            if observer.process.poll() is None:
                observer.close()

        assert len(perf.RESULTS) == 1
        summary = perf.RESULTS[0]

        assert not summary["sampling_errors"]
        assert summary["successful"] == 180
        assert summary["technical_lock_timeouts"] == 0
        assert summary["unexpected_errors"] == 0

        before = counters["before"]
        after = counters["after"]

        delta = {
            key: after[key] - before[key]
            for key in before.keys() & after.keys()
        }

        assert delta["nr_periods"] > 0

        summary["scenario"] = mode
        summary["clearing_accounts"] = len(
            clearing_accounts
        )
        summary["cpu_counter_delta"] = delta
        summary["throttled_period_percent"] = round(
            100 * delta["nr_throttled"]
            / delta["nr_periods"], 2
        )

    perf_resource_monitor = perf.sample_resources

    perf.prepare_workload = prepare
    perf.Session = MeasuredSession
    perf.sample_resources = sample_resources
    perf.sample_database = sample_database
    perf.validate_tier = validate_tier
    con.expect_balance = expect_balance

    perf.main()

    assert len(perf.RESULTS) == 1
    return perf.RESULTS[0]


def main():
    before = inventory()
    results = []

    try:
        for mode in ("shared", "independent"):
            print(f"\n=== SCENARIO: {mode.upper()} ===")
            results.append(run_scenario(mode))

            assert inventory() == before
            print("PASS: Runtime inventory restored")

    finally:
        restored = inventory() == before
        print("Runtime inventory restored:", restored)
        assert restored

    shared, independent = results

    comparison = {
        "activity": "WBS-006.05",
        "step": "2.6.5",
        "status": "PASS",
        "shared": shared,
        "independent": independent,
        "throughput_change_percent": round(
            100 * (
                independent[
                    "successful_commitments_per_second"
                ]
                / shared[
                    "successful_commitments_per_second"
                ] - 1
            ), 2
        ),
        "p95_latency_reduction_percent": round(
            100 * (
                1 - independent["client"]["p95_ms"]
                / shared["client"]["p95_ms"]
            ), 2
        ),
        "financial_discrepancies": 0,
        "runtime_cleanup": "PASS",
        "architecture_change_authorized": False,
        "production_performance_certified": False,
        "publication_authorized": False,
        "deployment_authorized": False,
        "independent_security_clearance": False,
        "security_risk_acceptance": False,
        "governance_publication_authorized": False,
    }

    print("=== CLEARING COMPARISON ACCEPTANCE ===")
    print(json.dumps(comparison, indent=2))


if __name__ == "__main__":
    main()
