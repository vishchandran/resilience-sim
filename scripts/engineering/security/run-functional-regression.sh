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
      -r infra/build/python/dependencies/bootstrap.lock

    /tmp/regression-env/bin/python -m pip \
      --isolated install \
      --index-url https://pypi.org/simple \
      --require-hashes \
      --only-binary=:all: \
      -r services/reference-service/requirements.lock \
      -r tests/dependencies/requirements.lock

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
