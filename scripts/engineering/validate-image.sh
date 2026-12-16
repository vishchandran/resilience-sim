#!/usr/bin/env bash
set -euo pipefail

IMAGE="${1:?Image name required}"

echo "Validating: $IMAGE"

ARCH=$(docker image inspect "$IMAGE" \
  --format '{{.Architecture}}')

OS=$(docker image inspect "$IMAGE" \
  --format '{{.Os}}')

USER_ID=$(docker image inspect "$IMAGE" \
  --format '{{.Config.User}}')

[[ "$ARCH" == "arm64" ]]
echo "PASS: ARM64 architecture"

[[ "$OS" == "linux" ]]
echo "PASS: Linux operating system"

[[ "$USER_ID" == "10001:10001" ]]
echo "PASS: Non-root image configuration"

docker run --rm \
  --platform linux/arm64 \
  --network none \
  --read-only \
  --cap-drop ALL \
  --security-opt no-new-privileges:true \
  --entrypoint sh \
  "$IMAGE" -ec '
    test "$(uname -m)" = "aarch64"
    echo "PASS: Native ARM64 execution"

    test "$(id -u)" = "10001"
    test "$(id -g)" = "10001"
    echo "PASS: Runtime identity"

    python -c "
from importlib.metadata import version
from pathlib import Path
import re

lock = Path(\"/app/requirements.lock\").read_text()
packages = re.findall(r\"(?m)^([A-Za-z0-9_.-]+)==([^\\s]+)\", lock)

if not packages:
    raise SystemExit(\"FAIL: No locked dependencies found\")

for name, expected in packages:
    actual = version(name)
    if actual != expected:
        raise SystemExit(f\"FAIL: {name}: {actual} != {expected}\")

print(f\"PASS: All {len(packages)} locked dependency versions verified\")
"

    python -c "
from importlib.util import find_spec

for name in (\"pip\", \"setuptools\"):
    if find_spec(name) is not None:
        raise SystemExit(f\"FAIL: Unnecessary runtime package: {name}\")

print(\"PASS: Package management tooling absent\")
"

    python -c "from application.main import app"
    echo "PASS: Application import"

    test -f /app/requirements.lock
    echo "PASS: Dependency lock present"

    test -f /app/application/main.py
    echo "PASS: Application entry point present"
  '

echo "PASS: All 10 image validation checks"
