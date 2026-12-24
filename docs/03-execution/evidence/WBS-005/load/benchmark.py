import concurrent.futures
import json
import pathlib
import statistics
import subprocess
import sys
import time

root = pathlib.Path(sys.argv[1])
preflight = json.loads(
    (root / "preflight.json").read_text()
)

MIB = 1048576

applications = {
    "ca": preflight["ca"]["container"],
    "us": preflight["us"]["container"],
    "collector":
        "wbs00401-observability-otel-collector-1",
}

def run(*args):
    return subprocess.check_output(
        args, text=True, timeout=30
    ).strip()

def save(name, value):
    (root / name).write_text(
        json.dumps(value, indent=2) + "\n"
    )

endpoint = run(
    "docker", "context", "inspect",
    "--format", "{{.Endpoints.docker.Host}}"
)

assert endpoint.startswith("unix://")
socket = endpoint[len("unix://"):]

def inspect(name):
    item = json.loads(
        run("docker", "inspect", name)
    )[0]

    return {
        "id": item["Id"],
        "image": item["Image"],
        "started_at": item["State"]["StartedAt"],
        "restart_count": item["RestartCount"],
        "running": item["State"]["Running"],
        "oom_killed": item["State"]["OOMKilled"],
        "health": item["State"].get(
            "Health", {}
        ).get("Status"),
        "memory_limit": item["HostConfig"]["Memory"],
        "nano_cpus": item["HostConfig"]["NanoCpus"],
    }

def stats(pair):
    key, name = pair

    data = json.loads(run(
        "curl", "--silent", "--show-error",
        "--fail", "--max-time", "10",
        "--unix-socket", socket,
        "http://localhost/containers/" + name +
        "/stats?stream=false&one-shot=true"
    ))

    memory = data["memory_stats"]
    cpu = data["cpu_stats"]
    throttle = cpu["throttling_data"]

    return key, {
        "timestamp": data["read"],
        "wall_time": time.time(),
        "working_set_mib": (
            memory["usage"] -
            memory["stats"]["inactive_file"]
        ) / MIB,
        "raw_memory_mib": memory["usage"] / MIB,
        "memory_limit_mib": memory["limit"] / MIB,
        "cpu_ns": cpu["cpu_usage"]["total_usage"],
        "system_cpu_ns": cpu["system_cpu_usage"],
        "online_cpus": cpu["online_cpus"],
        "periods": throttle["periods"],
        "throttled_periods": throttle["throttled_periods"],
        "throttled_ns": throttle["throttled_time"],
    }

def sample(targets):
    with concurrent.futures.ThreadPoolExecutor(
        max_workers=len(targets)
    ) as pool:
        return dict(pool.map(stats, targets.items()))

before = {
    key: inspect(name)
    for key, name in applications.items()
}

for key, item in before.items():
    assert item["running"], key
    assert not item["oom_killed"], key
    if key != "collector":
        assert item["health"] == "healthy", key

save("runtime-before.json", before)

all_summaries = []

for cycle in (1, 2):
    print(f"=== WORKLOAD CYCLE {cycle} ===", flush=True)

    generators = {}
    processes = {}
    files = {}
    snapshots = []

    start_at = time.time() + 20
    load_end = start_at + 30

    try:
        for region in ("ca", "us"):
            config = preflight[region]
            name = f"wbs005-load-{region}-{cycle}"

            existing = subprocess.run(
                ["docker", "container", "inspect", name],
                capture_output=True
            )

            assert existing.returncode != 0, name

            output = run(
                "docker", "run", "-d",
                "--name", name,
                "--pull", "never",
                "--platform", "linux/arm64",
                "--network",
                config["application_network"],
                "--memory", "128m",
                "--cpus", "1",
                "--read-only",
                "--cap-drop", "ALL",
                "--security-opt",
                "no-new-privileges:true",
                "--no-healthcheck",
                "--entrypoint", "python",
                "--mount",
                f"type=bind,src={root / 'traffic.py'},"
                "dst=/benchmark.py,readonly",
                config["image"],
                "/benchmark.py",
                region,
                config["target_address"],
                "30",
                str(start_at)
            )

            generators[region] = name

            print(
                f"Generator {region}: {output[:12]}",
                flush=True
            )

        assert time.time() < start_at - 2

        targets = {
            **applications,
            **{
                "generator_" + key: name
                for key, name in generators.items()
            },
        }

        for index in range(30):
            target = start_at + index
            time.sleep(max(0, target - time.time()))

            active = dict(targets)

            for region, name in generators.items():
                if not inspect(name)["running"]:
                    active.pop("generator_" + region)

            snapshot = sample(active)

            snapshots.append({
                "sample": index,
                "phase": "load",
                "components": snapshot,
            })

            if index % 5 == 0:
                print(
                    f"Load sample {index:02d}: " +
                    " ".join(
                        f"{key}="
                        f"{item['working_set_mib']:.2f}MiB"
                        for key, item in snapshot.items()
                    ),
                    flush=True
                )

        for region, name in generators.items():
            exit_code = run("docker", "wait", name)

            logs = run("docker", "logs", name)

            (root / f"cycle-{cycle}-{region}.json"
             ).write_text(logs + "\n")

            assert exit_code == "0", (region, logs)

            result = json.loads(logs)["summary"]

            print(
                f"Cycle {cycle} {region}:",
                json.dumps(result),
                flush=True
            )

        recovery_start = time.monotonic()

        for index in range(15):
            target = recovery_start + index
            time.sleep(max(0, target - time.monotonic()))

            snapshots.append({
                "sample": index,
                "phase": "recovery",
                "components": sample(applications),
            })

        save(f"cycle-{cycle}-samples.json", snapshots)

        summary = {}

        for key in targets:
            selected = [
                row["components"][key]
                for row in snapshots
                if row["phase"] == "load"
                and key in row["components"]
            ]

            assert len(selected) >= 2, key

            first, last = selected[0], selected[-1]

            periods = last["periods"] - first["periods"]

            throttled = (
                last["throttled_periods"] -
                first["throttled_periods"]
            )

            cpu = []

            for a, b in zip(selected, selected[1:]):
                system = (
                    b["system_cpu_ns"] -
                    a["system_cpu_ns"]
                )

                usage = b["cpu_ns"] - a["cpu_ns"]

                assert system > 0 and usage >= 0

                cpu.append(
                    usage / system *
                    b["online_cpus"] * 100
                )

            assert periods >= throttled >= 0

            summary[key] = {
                "load_samples": len(selected),
                "memory_median_mib": round(
                    statistics.median(
                        x["working_set_mib"]
                        for x in selected
                    ), 3
                ),
                "memory_sampled_max_mib": round(
                    max(
                        x["working_set_mib"]
                        for x in selected
                    ), 3
                ),
                "raw_memory_sampled_max_mib": round(
                    max(
                        x["raw_memory_mib"]
                        for x in selected
                    ), 3
                ),
                "memory_limit_mib":
                    first["memory_limit_mib"],
                "cpu_median_percent": round(
                    statistics.median(cpu), 3
                ),
                "cpu_interval_max_percent": round(
                    max(cpu), 3
                ),
                "throttled_periods_percent": (
                    round(throttled / periods * 100, 3)
                    if periods else None
                ),
                "throttled_time_ms": round(
                    (last["throttled_ns"] -
                     first["throttled_ns"]) / 1000000,
                    3
                ),
            }

            recovery = [
                row["components"][key]
                for row in snapshots
                if row["phase"] == "recovery"
                and key in row["components"]
            ]

            if recovery:
                summary[key]["recovery_median_mib"] = round(
                    statistics.median(
                        x["working_set_mib"]
                        for x in recovery
                    ), 3
                )

            print(key, json.dumps(summary[key]), flush=True)

        save(f"cycle-{cycle}-summary.json", summary)

        all_summaries.append(summary)

        for region, name in generators.items():
            state = inspect(name)
            save(
                f"cycle-{cycle}-{region}-generator-state.json",
                state
            )
            assert not state["oom_killed"], region

    finally:
        for name in generators.values():
            subprocess.run(
                ["docker", "rm", "-f", name],
                check=True,
                stdout=subprocess.DEVNULL
            )

        print("Temporary generators removed", flush=True)

after = {
    key: inspect(name)
    for key, name in applications.items()
}

save("runtime-after.json", after)

assert before == after, "Application continuity changed"

save("combined-summary.json", all_summaries)

print("PASS: Two workload cycles collected")
print("PASS: Application continuity preserved")
print("PASS: Temporary generators removed")
print("PASS: Resource and latency evidence retained")
