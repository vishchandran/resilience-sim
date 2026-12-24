import concurrent.futures
import csv
import json
import pathlib
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone

root = pathlib.Path(sys.argv[1])

containers = {
    "ca": "wbs00401-observability-reference-a-1",
    "us": "wbs00401-observability-reference-b-1",
    "collector": "wbs00401-observability-otel-collector-1",
}

MIB = 1048576

def run(*args):
    return subprocess.check_output(
        args, text=True, timeout=30
    ).strip()

def save(name, data):
    (root / name).write_text(
        json.dumps(data, indent=2) + "\n"
    )

endpoint = run(
    "docker", "context", "inspect",
    "--format", "{{.Endpoints.docker.Host}}"
)

assert endpoint.startswith("unix://"), endpoint

socket = endpoint[len("unix://"):]

def inspect():
    result = {}

    for region, name in containers.items():
        item = json.loads(
            run("docker", "inspect", name)
        )[0]

        result[region] = {
            "id": item["Id"],
            "image": item["Image"],
            "running": item["State"]["Running"],
            "started_at": item["State"]["StartedAt"],
            "restart_count": item["RestartCount"],
            "oom_killed": item["State"]["OOMKilled"],
            "health": item["State"].get(
                "Health", {}
            ).get("Status"),
            "memory_limit": item["HostConfig"]["Memory"],
            "nano_cpus": item["HostConfig"]["NanoCpus"],
            "readonly_rootfs":
                item["HostConfig"]["ReadonlyRootfs"],
        }

    return result

def stats(region):
    name = containers[region]

    data = json.loads(run(
        "curl", "--silent", "--show-error",
        "--fail", "--max-time", "15",
        "--unix-socket", socket,
        "http://localhost/containers/" + name +
        "/stats?stream=false&one-shot=true"
    ))

    memory = data["memory_stats"]
    cpu = data["cpu_stats"]
    throttle = cpu["throttling_data"]

    assert memory["limit"] > 0
    assert "inactive_file" in memory["stats"]

    usage = memory["usage"]
    cache = memory["stats"]["inactive_file"]

    assert 0 <= cache <= usage

    return {
        "region": region,
        "timestamp": data["read"],
        "monotonic": time.monotonic(),
        "raw_memory_bytes": usage,
        "working_set_bytes": usage - cache,
        "memory_limit_bytes": memory["limit"],
        "cpu_usage_ns": cpu["cpu_usage"]["total_usage"],
        "system_cpu_usage_ns": cpu["system_cpu_usage"],
        "online_cpus": cpu["online_cpus"],
        "cpu_periods": throttle["periods"],
        "throttled_periods": throttle["throttled_periods"],
        "throttled_time_ns": throttle["throttled_time"],
        "memory_lifetime_peak_bytes":
            memory.get("max_usage"),
        "pids": data.get("pids_stats", {}).get("current"),
    }

def sample():
    with concurrent.futures.ThreadPoolExecutor(
        max_workers=3
    ) as executor:
        return {
            item["region"]: item
            for item in executor.map(stats, containers)
        }

before = inspect()

for region, item in before.items():
    assert item["running"], region
    assert not item["oom_killed"], region
    assert item["readonly_rootfs"], region

    if region != "collector":
        assert item["health"] == "healthy", region

save("runtime-before.json", before)

print("PASS: Runtime readiness")

probe = sample()

for region, item in probe.items():
    assert item["memory_limit_bytes"] == \
        before[region]["memory_limit"]

save("api-preflight.json", probe)

print("PASS: External API compatibility for all containers")

print("=== SETTLING PERIOD: 15 SECONDS ===", flush=True)
time.sleep(15)

print("=== IDLE SAMPLING: 60 SECONDS ===", flush=True)

start = time.monotonic()
snapshots = []
rows = []

for index in range(13):
    target = start + index * 5
    time.sleep(max(0, target - time.monotonic()))

    current = sample()
    snapshots.append(current)

    for region, item in current.items():
        cpu_percent = None

        if index:
            previous = snapshots[index - 1][region]

            cpu_delta = (
                item["cpu_usage_ns"] -
                previous["cpu_usage_ns"]
            )

            system_delta = (
                item["system_cpu_usage_ns"] -
                previous["system_cpu_usage_ns"]
            )

            assert cpu_delta >= 0
            assert system_delta > 0

            cpu_percent = (
                cpu_delta / system_delta *
                item["online_cpus"] * 100
            )

        row = {
            "sample": index,
            "region": region,
            "timestamp": item["timestamp"],
            "elapsed_seconds": round(
                item["monotonic"] - start, 3
            ),
            "raw_memory_mib": round(
                item["raw_memory_bytes"] / MIB, 4
            ),
            "working_set_mib": round(
                item["working_set_bytes"] / MIB, 4
            ),
            "memory_limit_mib":
                item["memory_limit_bytes"] / MIB,
            "cpu_percent": (
                round(cpu_percent, 4)
                if cpu_percent is not None else None
            ),
            "cpu_periods": item["cpu_periods"],
            "throttled_periods": item["throttled_periods"],
            "throttled_time_ns": item["throttled_time_ns"],
            "pids": item["pids"],
        }

        rows.append(row)

        print(
            f'{index:02d} {region:10s} '
            f'WorkingSet={row["working_set_mib"]:7.2f} MiB '
            f'Raw={row["raw_memory_mib"]:7.2f} MiB '
            f'CPU={row["cpu_percent"]}',
            flush=True
        )

save("raw-snapshots.json", snapshots)

with (root / "idle-samples.csv").open("w") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(rows[0])
    )
    writer.writeheader()
    writer.writerows(rows)

after = inspect()
save("runtime-after.json", after)

assert before == after, "Runtime continuity changed"
assert len(rows) == 39

summary = {}

print("=== IDLE BASELINE SUMMARY ===")

for region in containers:
    selected = [
        row for row in rows
        if row["region"] == region
    ]

    working = [
        row["working_set_mib"] for row in selected
    ]

    raw = [
        row["raw_memory_mib"] for row in selected
    ]

    cpu = [
        row["cpu_percent"] for row in selected
        if row["cpu_percent"] is not None
    ]

    first = snapshots[0][region]
    last = snapshots[-1][region]

    periods = last["cpu_periods"] - first["cpu_periods"]

    throttled = (
        last["throttled_periods"] -
        first["throttled_periods"]
    )

    throttle_time = (
        last["throttled_time_ns"] -
        first["throttled_time_ns"]
    )

    assert periods >= throttled >= 0
    assert throttle_time >= 0

    summary[region] = {
        "memory_samples": len(working),
        "cpu_intervals": len(cpu),
        "working_set_min_mib": round(min(working), 3),
        "working_set_median_mib": round(
            statistics.median(working), 3
        ),
        "working_set_sampled_max_mib": round(
            max(working), 3
        ),
        "raw_memory_sampled_max_mib": round(max(raw), 3),
        "cpu_median_percent": round(
            statistics.median(cpu), 3
        ),
        "cpu_interval_max_percent": max(cpu),
        "cpu_periods_delta": periods,
        "throttled_periods_delta": throttled,
        "throttled_time_delta_ms": round(
            throttle_time / 1000000, 3
        ),
        "throttled_periods_percent": (
            round(throttled / periods * 100, 3)
            if periods else None
        ),
        "lifetime_memory_peak_bytes":
            last["memory_lifetime_peak_bytes"],
        "measurement_duration_seconds": round(
            last["monotonic"] - first["monotonic"], 3
        ),
    }

    print(region, json.dumps(summary[region]))

aggregate = [
    sum(
        row["working_set_mib"]
        for row in rows
        if row["sample"] == index
    )
    for index in range(13)
]

summary["aggregate"] = {
    "working_set_median_mib": round(
        statistics.median(aggregate), 3
    ),
    "working_set_sampled_max_mib": round(
        max(aggregate), 3
    ),
    "combined_container_limit_mib": 320,
    "measurement_scope": "three running components",
    "full_stack_capacity_validated": False,
    "instantaneous_peak_validated": False,
}

print("aggregate", json.dumps(summary["aggregate"]))

save("idle-summary.json", summary)

print("PASS: 39 memory samples retained")
print("PASS: 36 CPU measurement intervals retained")
print("PASS: Interval throttling counters retained")
print("PASS: Container continuity verified")
print("PASS: Corrected idle benchmark completed")
