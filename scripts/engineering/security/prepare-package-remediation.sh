#!/usr/bin/env bash
set -Eeuo pipefail

SECURITY="$(cd "$(dirname "$0")" && pwd -P)"

[[ $# -eq 3 ]] || exit 64

PLAN="$1"
REPOSITORY="$2"
OUTPUT="$3"

[[ ! -e "$OUTPUT" ]] || exit 65

PARAMETERS=$(node --input-type=module - "$PLAN" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const report = JSON.parse(
  fs.readFileSync(process.argv[2], 'utf8')
);

assert.equal(report.schema_version, 1);
assert.equal(report.coverageComplete, true);
assert.equal(
  report.plan.decision,
  'ASSESS_REMEDIATION_CANDIDATES'
);

assert.equal(report.plan.unresolved.length, 0);
assert.equal(report.plan.packageCandidates.length, 1);

const candidate = report.plan.packageCandidates[0];

assert.match(
  candidate.baseReference,
  /^(docker\.io\/library\/)?(python|alpine|postgres):[a-zA-Z0-9._-]+@sha256:[a-f0-9]{64}$/
);

assert.match(
  candidate.packageName,
  /^[a-zA-Z0-9][a-zA-Z0-9._+-]*$/
);

assert.match(
  candidate.packageVersion,
  /^[0-9][a-zA-Z0-9._+-]*-r[0-9]+$/
);

console.log(candidate.baseReference);
console.log(candidate.packageName);
console.log(candidate.packageVersion);
JS
)

BASE=$(printf '%s\n' "$PARAMETERS" | sed -n '1p')
PACKAGE=$(printf '%s\n' "$PARAMETERS" | sed -n '2p')
VERSION=$(printf '%s\n' "$PARAMETERS" | sed -n '3p')

echo "Candidate base: $BASE"
echo "Candidate package: $PACKAGE"
echo "Candidate version: $VERSION"

mkdir -m 700 "$OUTPUT"

bash "$SECURITY/acquire-alpine-package.sh" \
    "$BASE" \
    "$REPOSITORY" \
    "$PACKAGE" \
    "$VERSION" \
    "$OUTPUT/acquisition"

node "$SECURITY/generate-package-lock.mjs" \
    "$PLAN" \
    "$OUTPUT/acquisition" \
    "$OUTPUT/package-lock.json"

echo "Package preparation: PASS"
echo "Runtime rebuild authorization: FALSE"
echo "PR authorization: FALSE"
