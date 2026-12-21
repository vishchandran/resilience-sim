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
