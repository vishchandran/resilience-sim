#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../../.."

IMAGE="${1:?Image required}"
REPORT="${2:?Report path required}"

rm -f "$REPORT"

ARCHIVE=$(mktemp) || exit 2

trap 'rm -f "$ARCHIVE"' EXIT

SCANNER="aquasec/trivy@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"

scan_failed() {
  rm -f "$REPORT"
  echo "ERROR: Scanner infrastructure or evidence validation failed" >&2
  exit 2
}

docker save "$IMAGE" -o "$ARCHIVE" || scan_failed

if [[ -n "${SECURITY_SCAN_DB:-}" ]]; then

  CACHE="$(cd "$SECURITY_SCAN_DB" && pwd)" || scan_failed

  test -s "$CACHE/db/trivy.db" || scan_failed
  test -s "$CACHE/db/metadata.json" || scan_failed
  test -s "$CACHE/snapshot.json" || scan_failed

  node scripts/engineering/security/verify-scan-db.mjs \
    "$CACHE" || scan_failed

  docker run --user "$(id -u):$(id -g)" --rm --network none \
    -v "$ARCHIVE:/scan/image.tar:ro" \
    -v "$CACHE:/cache" \
    "$SCANNER" image --input /scan/image.tar \
    --cache-dir /cache \
    --skip-db-update \
    --offline-scan \
    --scanners vuln \
    --severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL \
    --format json --exit-code 0 \
    > "$REPORT" || scan_failed

  node scripts/engineering/security/verify-scan-db.mjs \
    "$CACHE" || scan_failed

else

  docker run --user "$(id -u):$(id -g)" --rm \
    --tmpfs /cache:rw,nosuid,nodev,mode=1777 \
    -v "$ARCHIVE:/scan/image.tar:ro" \
    "$SCANNER" image --input /scan/image.tar \
    --cache-dir /cache \
    --scanners vuln \
    --severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL \
    --format json --exit-code 0 \
    > "$REPORT" || scan_failed

fi

node scripts/engineering/security/evaluate-scan.mjs \
  engineering "$REPORT" > /dev/null || scan_failed

GATE_EXIT=0

node scripts/engineering/security/evaluate-scan.mjs \
  publication "$REPORT" || GATE_EXIT=$?

case "$GATE_EXIT" in
  0)
    echo "SECURITY_GATE_RESULT=PASS"
    exit 0
    ;;
  1)
    echo "SECURITY_GATE_RESULT=POLICY_BLOCKED"
    exit 1
    ;;
  *)
    scan_failed
    ;;
esac
