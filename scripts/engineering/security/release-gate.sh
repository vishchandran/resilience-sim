#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../../.."

IMAGE="${1:?Image required}"
REPORT="${2:?Report path required}"
ARCHIVE=$(mktemp)
trap 'rm -f "$ARCHIVE"' EXIT

SCANNER="aquasec/trivy@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"

docker save "$IMAGE" -o "$ARCHIVE"

docker run --rm \
  -v "$ARCHIVE:/scan/image.tar:ro" \
  "$SCANNER" image --input /scan/image.tar \
  --scanners vuln \
  --severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL \
  --format json --exit-code 0 > "$REPORT"

node scripts/engineering/security/evaluate-scan.mjs \
  publication "$REPORT"
