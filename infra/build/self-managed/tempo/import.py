import json
import pathlib
import sys

base = pathlib.Path(sys.argv[1])
candidate = sys.argv[2]
mode = sys.argv[3]

original = json.loads(
    (base / "official-inspect.json").read_text()
)[0]

cfg = original["Config"]

if cfg.get("Entrypoint") != ["/tempo"]:
    raise ValueError("Unexpected official entrypoint")

if cfg.get("User") != "10001:10001":
    raise ValueError("Unexpected official runtime user")

if original["Architecture"] != "arm64":
    raise ValueError("Unexpected donor architecture")

args = ["docker", "import", "--platform", "linux/arm64"]

def change(value):
    args.extend(["--change", value])

for field, instruction in (
    ("User", "USER"),
    ("WorkingDir", "WORKDIR"),
    ("StopSignal", "STOPSIGNAL"),
):
    if cfg.get(field):
        change(f"{instruction} {cfg[field]}")

for field, instruction in (
    ("Entrypoint", "ENTRYPOINT"),
    ("Cmd", "CMD"),
):
    if cfg.get(field) is not None:
        change(f"{instruction} {json.dumps(cfg[field])}")

for value in cfg.get("Env") or []:
    key, val = value.split("=", 1)
    change(f"ENV {key}={json.dumps(val)}")

for value in cfg.get("ExposedPorts") or {}:
    change(f"EXPOSE {value}")

for value in cfg.get("Volumes") or {}:
    change(f"VOLUME {json.dumps([value])}")

labels = dict(cfg.get("Labels") or {})
labels["org.opencontainers.image.version"] = "3.1.2-sec004.2"
labels["io.resilience-sim.remediation"] = "SEC-004"

for key, value in labels.items():
    change(f"LABEL {key}={json.dumps(value)}")

if cfg.get("Healthcheck") or cfg.get("OnBuild"):
    raise ValueError("Additional runtime contract requires review")

args.extend([str(base / "corrected-rootfs.tar"), candidate])


if mode == "prepare":
    (base / "import-arguments.bin").write_bytes(
        b"".join(arg.encode("utf-8") + bytes([0]) for arg in args[1:])
    )
    sys.exit(0)

if mode != "verify":
    raise ValueError("Unsupported importer mode")

final = json.loads(
    (base / "candidate-inspect-raw.json").read_text()
)[0]

(base / "candidate-inspect.json").write_text(
    json.dumps(final, indent=2) + "\n"
)

fields = (
    "User", "WorkingDir", "Entrypoint", "Cmd", "Env",
    "ExposedPorts", "Volumes", "StopSignal",
    "Healthcheck", "OnBuild", "Shell",
)

for field in fields:
    if cfg.get(field) != final["Config"].get(field):
        raise ValueError(f"Runtime configuration mismatch: {field}")

if final["Config"].get("Labels") != labels:
    raise ValueError("Image labels mismatch")

if final["Architecture"] != "arm64" or final["Os"] != "linux":
    raise ValueError("Candidate platform mismatch")

layers = final["RootFS"]["Layers"]

if len(layers) != 1:
    raise ValueError("Expected a single clean filesystem layer")

if set(layers) & set(original["RootFS"]["Layers"]):
    raise ValueError("Original filesystem layer retained")

report = {
    "image": candidate,
    "imageID": final["Id"],
    "runtimeFieldsVerified": len(fields),
    "runtimeUser": final["Config"]["User"],
    "layers": len(layers),
    "retainedOriginalLayers": 0,
    "result": "PASS",
}

(base / "runtime-reconciliation.json").write_text(
    json.dumps(report, indent=2) + "\n"
)

print(json.dumps(report, indent=2))
