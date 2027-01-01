#!/usr/bin/env bash
set -euo pipefail

ROOT="${1:?Repository workspace required}"
REPORT="${2:?Regression evidence path required}"

ROOT="$(cd "$ROOT" && pwd)"

mkdir -p "$(dirname "$REPORT")"

REPORT="$(cd "$(dirname "$REPORT")" && pwd)/$(basename "$REPORT")"

rm -f "$REPORT"

cd "$ROOT"

BASE=$(node --input-type=module <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const inventory = JSON.parse(fs.readFileSync(
  'config/security/base-images.json', 'utf8'
));

const image = inventory.images.find(
  item => item.id === 'python'
);

assert.ok(image);
assert.match(image.reference, /@sha256:[a-f0-9]{64}$/);

console.log(image.reference);
JS
)

if [[ "${SEC004_OPERATIONAL_MODE:-legacy}" == "qualify" ]]; then
  : "${SEC004_PYTHON_CANDIDATE:?Candidate identity required}"
  [[ "$SEC004_PYTHON_CANDIDATE" =~ ^sha256:[a-f0-9]{64}$ ]]
  test "$(docker image inspect "$SEC004_PYTHON_CANDIDATE" \
    --format '{{.Id}} {{.Os}}/{{.Architecture}}')" \
    = "$SEC004_PYTHON_CANDIDATE linux/arm64"
  BASE="$SEC004_PYTHON_CANDIDATE"
fi

docker run --rm \
  --platform linux/arm64 \
  --memory 512m \
  --cpus 1 \
  --cap-drop ALL \
  --security-opt no-new-privileges:true \
  -v "$ROOT:/workspace:ro" \
  -w /workspace \
  -e PYTHONPATH=/workspace/services/reference-service \
  -e PYTHONDONTWRITEBYTECODE=1 \
  "$BASE" \
  /bin/sh -ec '
    python -m venv /tmp/regression-env

    /tmp/regression-env/bin/python -m pip \
      --isolated install \
      --index-url https://pypi.org/simple \
      --require-hashes \
      --only-binary=:all: \
      -r infra/build/python/dependencies/requirements.txt

    /tmp/regression-env/bin/python -m pip \
      --isolated install \
      --index-url https://pypi.org/simple \
      --require-hashes \
      --only-binary=:all: \
      -r services/reference-service/requirements.txt \
      -r tests/dependencies/requirements.txt

    /tmp/regression-env/bin/python -m pip check

    /tmp/regression-env/bin/python -m pytest \
      tests/unit/reference-service \
      -q \
      -p no:cacheprovider \
      -W error::DeprecationWarning

    echo "PASS: Reference service functional regression"
  ' 2>&1 | tee "$REPORT"

grep -q '^PASS: Reference service functional regression$' \
  "$REPORT"


# BEGIN MANAGED POSTGRESQL REGRESSION

: "${POSTGRES_VALIDATION_IMAGE:?Managed PostgreSQL image required}"

# Build application dependencies from the workspace under assessment.
# Never rely on images left behind by previous development activity.

REGRESSION_TAG="sec004-regression-$(date -u +%Y%m%d%H%M%S)-$$"

export CIAM_VALIDATION_IMAGE="resilience-sim/ciam:$REGRESSION_TAG"
export GATEWAY_VALIDATION_IMAGE="resilience-sim/api-gateway:$REGRESSION_TAG"

cleanup_application_images() {
    local rc=0

    for image in "$CIAM_VALIDATION_IMAGE" "$GATEWAY_VALIDATION_IMAGE"; do
        if docker image inspect "$image" >/dev/null 2>&1; then
            docker image rm "$image" >/dev/null || rc=1
        fi

        if docker image inspect "$image" >/dev/null 2>&1; then
            rc=1
        fi
    done

    if [[ "$rc" -eq 0 ]]; then
        echo "PASS: Regression application image cleanup"
    else
        echo "FAIL: Regression application image cleanup"
    fi

    return "$rc"
}

finish_regression() {
    local rc=$?
    trap - EXIT

    if ! cleanup_application_images >> "$REPORT" 2>&1; then
        rc=1
    fi

    exit "$rc"
}

trap finish_regression EXIT

echo "=== Build source-bound application dependencies ===" \
    | tee -a "$REPORT"

bash scripts/engineering/build-service.sh ciam "$REGRESSION_TAG" \
    2>&1 | tee -a "$REPORT"

bash scripts/engineering/build-service.sh api-gateway "$REGRESSION_TAG" \
    2>&1 | tee -a "$REPORT"

for image in "$CIAM_VALIDATION_IMAGE" "$GATEWAY_VALIDATION_IMAGE"; do
    test "$(docker image inspect "$image" \
        --format '{{.Architecture}}')" = "arm64"

    docker image inspect "$image" \
        --format 'Image={{.Id}} Architecture={{.Architecture}} OS={{.Os}}' \
        | tee -a "$REPORT"
done

echo "PASS: Source-bound application dependencies built" \
    | tee -a "$REPORT"


bash scripts/engineering/postgresql/validate-regression.sh \
  2>&1 | tee -a "$REPORT"

grep -Fq \
  'PASS: PostgreSQL functional regression — 10/10' \
  "$REPORT"

bash scripts/engineering/ciam/validate-integration.sh \
  2>&1 | tee -a "$REPORT"

grep -Fq \
  'PASS: All 17 CIAM integration scenarios completed' \
  "$REPORT"

bash scripts/engineering/gateway/validate-interoperability.sh \
  2>&1 | tee -a "$REPORT"

grep -Fq \
  'PASS: All 12 gateway interoperability scenarios' \
  "$REPORT"

echo "PASS: Managed PostgreSQL application regression" \
  | tee -a "$REPORT"

# END MANAGED POSTGRESQL REGRESSION
