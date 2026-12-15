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

    python -m pip check
    echo "PASS: Dependency consistency"

    test -f /app/requirements.lock
    echo "PASS: Dependency lock present"

    test -f /app/application/main.py
    echo "PASS: Application entry point present"
  '

echo "PASS: All 8 image validation checks"
