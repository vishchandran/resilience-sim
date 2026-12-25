import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent

EXPECTED = {
    "validate-ledger-concurrency.py":
        "09330c5df5c758509925fc2f9821b67c90bb40baf1a97e123209b69a528d14fc",
    "validate-ledger-performance.py":
        "8c82b6bd1e8f880e29e2f2ad556fcecaf822afc05731aefc606b6edd96b68156",
    "validate-ledger-clearing-comparison.py":
        "12b58524562e15872776aa96c94778cc19884d5d53e8c188d941eea21c3ebd98",
}


def verify_sources():
    for name, digest in EXPECTED.items():
        actual = hashlib.sha256(
            (ROOT / name).read_bytes()
        ).hexdigest()

        assert actual == digest, name

    print("PASS: Validated source integrity")


verify_sources()

spec = importlib.util.spec_from_file_location(
    "clearing_comparison",
    ROOT / "validate-ledger-clearing-comparison.py",
)

comparison = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comparison)

original_load = comparison.load_harness

BASELINE_CPU = 250000000
DIAGNOSTIC_CPU = 500000000
MEMORY = 96 * 1024 * 1024

BASELINE = {
    "shared": {
        "tps": 69.527,
        "p95_ms": 197.397,
        "p99_ms": 486.377,
        "throttled_period_percent": 100.0,
        "blocked_workers": 5,
    },
    "independent": {
        "tps": 43.982,
        "p95_ms": 287.472,
        "p99_ms": 588.204,
        "throttled_period_percent": 100.0,
        "blocked_workers": 0,
    },
}


def inspect_runtime(container):
    result = subprocess.check_output(
        ["docker", "inspect", container],
        text=True,
    )

    return json.loads(result)[0]


def verify_runtime(container, expected_cpu):
    runtime = inspect_runtime(container)
    config = runtime["HostConfig"]

    assert config["NanoCpus"] == expected_cpu
    assert config["Memory"] == MEMORY
    assert config["MemorySwap"] == MEMORY
    assert config["NetworkMode"] == "none"
    assert runtime["RestartCount"] == 0
    assert not runtime["State"]["OOMKilled"]
    assert runtime["State"]["Running"]

    print(json.dumps({
        "container": container,
        "cpu_allocation": expected_cpu / 1e9,
        "memory_mib": config["Memory"] / 1024**2,
        "network_mode": config["NetworkMode"],
        "restart_count": runtime["RestartCount"],
        "oom_killed": runtime["State"]["OOMKilled"],
    }))


def update_cpu(container, cpu):
    subprocess.run(
        [
            "docker", "update",
            "--cpus", str(cpu),
            container,
        ],
        check=True,
        text=True,
        capture_output=True,
    )


def load_diagnostic_harness():
    perf = original_load()
    original_main = perf.main

    def diagnostic_main():
        original_commitments = perf.com.validate_commitments

        def controlled_main():
            container = perf.base.CONTAINER

            verify_runtime(container, BASELINE_CPU)

            try:
                update_cpu(container, 0.50)

                verify_runtime(
                    container, DIAGNOSTIC_CPU
                )

                print(
                    "PASS: Temporary 0.50 CPU allocation"
                )

                workload()

                verify_runtime(
                    container, DIAGNOSTIC_CPU
                )

            finally:
                update_cpu(container, 0.25)

                verify_runtime(
                    container, BASELINE_CPU
                )

                print(
                    "PASS: Original 0.25 CPU restored"
                )

        inherited_main = perf.com.main

        def controlled_inherited_main():
            nonlocal workload

            workload = perf.com.validate_commitments

            perf.com.validate_commitments = (
                controlled_main
            )

            try:
                inherited_main()
            finally:
                perf.com.validate_commitments = (
                    workload
                )

        workload = original_commitments

        perf.com.main = controlled_inherited_main

        try:
            original_main()
        finally:
            perf.com.main = inherited_main

    perf.main = diagnostic_main

    return perf


comparison.load_harness = load_diagnostic_harness


def main():
    before = comparison.inventory()
    results = {}

    try:
        for mode in ("shared", "independent"):
            print(
                f"\n=== CPU SENSITIVITY: "
                f"{mode.upper()} / 0.50 CPU ==="
            )

            result = comparison.run_scenario(mode)

            assert result["successful"] == 180
            assert result["technical_lock_timeouts"] == 0
            assert result["unexpected_errors"] == 0
            assert result["financial_reconciliation"] == "PASS"
            assert result["active_failed_reservations"] == 0
            assert not result["sampling_errors"]

            result["cpu_allocation"] = 0.50
            result["memory_mib"] = 96

            baseline = BASELINE[mode]

            result["baseline_025_cpu"] = baseline

            result["throughput_improvement_percent"] = round(
                100 * (
                    result[
                        "successful_commitments_per_second"
                    ] / baseline["tps"] - 1
                ), 2
            )

            result["p95_reduction_percent"] = round(
                100 * (
                    1 - result["client"]["p95_ms"]
                    / baseline["p95_ms"]
                ), 2
            )

            result["p99_reduction_percent"] = round(
                100 * (
                    1 - result["client"]["p99_ms"]
                    / baseline["p99_ms"]
                ), 2
            )

            results[mode] = result

            assert comparison.inventory() == before

            print("PASS: Runtime inventory restored")

    finally:
        restored = comparison.inventory() == before

        print("Runtime inventory restored:", restored)

        assert restored

    verify_sources()

    shared = results["shared"]
    independent = results["independent"]

    summary = {
        "activity": "WBS-006.05",
        "step": "2.6.6",
        "status": "PASS",
        "total_successful_commitments": 360,
        "financial_discrepancies": 0,
        "technical_lock_timeouts": 0,
        "results": results,
        "independent_vs_shared_at_050_cpu": {
            "throughput_change_percent": round(
                100 * (
                    independent[
                        "successful_commitments_per_second"
                    ] / shared[
                        "successful_commitments_per_second"
                    ] - 1
                ), 2
            ),
            "p95_reduction_percent": round(
                100 * (
                    1 - independent["client"]["p95_ms"]
                    / shared["client"]["p95_ms"]
                ), 2
            ),
        },
        "runtime_cleanup": "PASS",
        "original_cpu_allocation_restored": True,
        "permanent_resource_change_authorized": False,
        "architecture_change_authorized": False,
        "production_performance_certified": False,
        "publication_authorized": False,
        "deployment_authorized": False,
        "independent_security_clearance": False,
        "security_risk_acceptance": False,
        "governance_publication_authorized": False,
    }

    print("=== CPU SENSITIVITY ACCEPTANCE ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
