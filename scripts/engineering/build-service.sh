#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

SERVICE="${1:?Service name required}"
VERSION="${2:?Image version required}"

if [[ ! "$SERVICE" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
  echo "ERROR: Invalid service name"
  exit 1
fi

CONTEXT="services/${SERVICE}"
DOCKERFILE="infra/build/python/Dockerfile"
IMAGE="resilience-sim/${SERVICE}:${VERSION}"


case "$SERVICE" in
  api-gateway|ledger)
    node scripts/engineering/validation/base-images.mjs

    ROOT="$PWD"
    TEMP_CONTEXT=$(mktemp -d)
    trap 'rm -rf "$TEMP_CONTEXT"' EXIT

    CACHE="${PYTHON_BUILD_TOOLING_CACHE:-$HOME/.resilience-sim/cache/build-tooling}"

    TARGET=ledger
    if [[ "$SERVICE" == "api-gateway" ]]; then
      TARGET=gateway
    else
      IMAGE="resilience-sim/account-ledger:${VERSION}"
    fi

    python3 scripts/engineering/prepare-python-service-context.py \
      --root "$ROOT" \
      --component "$SERVICE" \
      --destination "$TEMP_CONTEXT/context" \
      --cache "$CACHE"

    echo "Building hardened image: $IMAGE"

    docker buildx build \
      --platform linux/arm64 \
      --file "$TEMP_CONTEXT/context/Dockerfile" \
      --target "$TARGET" \
      --tag "$IMAGE" \
      --load \
      --progress=plain \
      "$TEMP_CONTEXT/context"

    test "$(docker image inspect "$IMAGE" --format '{{.Architecture}}')" = "arm64"
    test "$(docker image inspect "$IMAGE" --format '{{.Config.User}}')" = "10001:10001"

    docker image inspect "$IMAGE" \
      --format 'Image={{.Id}} Architecture={{.Architecture}} OS={{.Os}} User={{.Config.User}}'

    echo "PASS: Hardened application image built"
    exit 0
    ;;
esac

for file in \
  "$DOCKERFILE" \
  "infra/build/python/dependencies/requirements.txt" \
  "$CONTEXT/requirements.txt" \
  "$CONTEXT/application/main.py" \
  "$CONTEXT/.dockerignore"
do
  if [[ ! -f "$file" ]]; then
    echo "ERROR: Missing $file"
    exit 1
  fi
done

node scripts/engineering/validation/base-images.mjs

echo "Building: $IMAGE"

docker buildx build \
  --build-arg "ALPINE_UPDATES=$(date -u +%F)" \
  --platform linux/arm64 \
  --file "$DOCKERFILE" \
  --build-context bootstrap=infra/build/python/dependencies \
  --tag "$IMAGE" \
  --load \
  --progress=plain \
  "$CONTEXT"

docker image inspect "$IMAGE" \
  --format 'Image={{.Id}} Architecture={{.Architecture}} OS={{.Os}} User={{.Config.User}}'

echo "PASS: Application image built"
