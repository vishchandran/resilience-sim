#!/usr/bin/env bash
set -Eeuo pipefail

SECURITY="$(cd "$(dirname "$0")" && pwd -P)"
ROOT="$(cd "$SECURITY/../../.." && pwd -P)"

[[ $# -eq 3 ]] || exit 64

BUILD="$1"
PUBLISHED="$2"
OUTPUT="$3"

[[ "${SEC004_OPERATIONAL_MODE:-}" == "qualify" ]] \
    || exit 78

: "${SECURITY_SCAN_DB:?Shared scan database required}"

test -s "$BUILD/build-execution.json"
test -s "$PUBLISHED/inventory.json"
test ! -e "$OUTPUT"

BUILD="$(cd "$BUILD" && pwd -P)"
PUBLISHED="$(cd "$PUBLISHED" && pwd -P)"

mkdir -m 700 "$OUTPUT"
OUTPUT="$(cd "$OUTPUT" && pwd -P)"

cd "$ROOT"

node "$SECURITY/verify-scan-db.mjs" \
    "$SECURITY_SCAN_DB"

cp "$SECURITY_SCAN_DB/snapshot.json" \
    "$OUTPUT/database-snapshot.json"

node --input-type=module - \
    "$BUILD/build-execution.json" \
    "$PUBLISHED/inventory.json" \
    > "$OUTPUT/candidates.tsv" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const [buildFile, inventoryFile] = process.argv.slice(2);

const build = JSON.parse(fs.readFileSync(buildFile));
const inventory = JSON.parse(fs.readFileSync(inventoryFile));

assert.equal(build.schema_version, 1);
assert.equal(build.buildExecution, 'PASS');
assert.equal(build.mode, 'ENGINEERING_QUALIFICATION');
assert.equal(build.platform, 'linux/arm64');
assert.match(build.runId, /^[0-9]{8}T[0-9]{6}Z-[0-9]+$/);

assert.ok(Array.isArray(build.images));
assert.ok(build.images.length > 0);

for (const key of [
  'prAuthorized',
  'mergeAuthorized',
  'publicationAuthorized',
  'deploymentAuthorized',
  'issueClosureAuthorized'
]) {
  assert.equal(build[key], false);
}

const seen = new Set();

for (const image of build.images) {
  assert.ok([
    'python-runtime',
    'reference-service'
  ].includes(image.component));

  assert.ok(!seen.has(image.component));
  seen.add(image.component);

  assert.equal(image.build, 'PASS');
  assert.equal(image.installedPackageValidation, 'PASS');
  assert.equal(image.runtimeSmokeValidation, 'PASS');
  assert.equal(image.identityType, 'local-image-id');
  assert.equal(image.platform, 'linux/arm64');
  assert.match(image.identity, /^sha256:[a-f0-9]{64}$/);

  assert.equal(
    image.tag,
    `resilience-sim/${image.component}:${build.runId}-candidate`
  );

  const releases = inventory.filter(
    item => item.service === image.component
  );

  assert.equal(releases.length, 1);

  const release = releases[0];

  assert.equal(release.architecture, 'linux/arm64');

  assert.ok(release.image.startsWith(
    `ghcr.io/vishchandran/resilience-sim/${image.component}@sha256:`
  ));

  assert.match(release.image, /@sha256:[a-f0-9]{64}$/);

  console.log([
    image.component,
    image.tag,
    image.identity,
    release.image
  ].join('\t'));
}
JS

test -s "$OUTPUT/candidates.tsv"

while IFS=$'\t' read -r component tag identity published
do
    echo "=== Security qualification: $component ==="

    test "$(docker image inspect "$tag" \
        --format '{{.Id}} {{.Os}}/{{.Architecture}}')" \
        = "$identity linux/arm64"

    BASELINE_ID=$(docker image inspect "$published" \
        --format '{{.Id}} {{.Os}}/{{.Architecture}}')

    [[ "$BASELINE_ID" =~ ^sha256:[a-f0-9]{64}\ linux/arm64$ ]]

    test -s "$PUBLISHED/$component.json"

    node --input-type=module - \
        "$PUBLISHED/$component.json" \
        "${BASELINE_ID%% *}" "$OUTPUT/$component-baseline-proof.json" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const report = JSON.parse(
  fs.readFileSync(process.argv[2])
);

import { localProof } from './scripts/engineering/security/local-scan-identity.mjs';
const proof = localProof(process.argv[3], report.Metadata.ImageID);
if (proof) fs.writeFileSync(process.argv[4], JSON.stringify(proof), {flag:'wx'});
JS

    cp "$PUBLISHED/$component.json" \
        "$OUTPUT/$component-baseline.json"

    GATE_EXIT=0

    bash "$SECURITY/release-gate.sh" \
        "$identity" \
        "$OUTPUT/$component-candidate.json" \
        > "$OUTPUT/$component-scan.log" 2>&1 \
        || GATE_EXIT=$?

    case "$GATE_EXIT" in
        0|1)
            ;;
        *)
            echo "ERROR: Candidate scanner failed"
            tail -n 20 "$OUTPUT/$component-scan.log"
            exit 2
            ;;
    esac

    node --input-type=module - \
        "$OUTPUT/$component-candidate.json" \
        "$identity" "$GATE_EXIT" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const [file, identity, gateExit] = process.argv.slice(2);
const report = JSON.parse(fs.readFileSync(file));

assert.equal(report.SchemaVersion, 2);
assert.equal(report.ArtifactType, 'container_image');
import { localProof } from './scripts/engineering/security/local-scan-identity.mjs';
const proof = localProof(identity, report.Metadata.ImageID);
if (proof) fs.writeFileSync(file+'.proof', JSON.stringify(proof), {flag:'wx'});
assert.ok(Array.isArray(report.Results));
assert.ok(report.Results.length > 0);

const findings = report.Results.flatMap(
  item => item.Vulnerabilities || []
);

assert.equal(Number(gateExit), findings.length ? 1 : 0);

console.log(`Candidate vulnerability findings: ${findings.length}`);
JS

    node "$SECURITY/verify-scan-db.mjs" \
        "$SECURITY_SCAN_DB"

    cmp "$SECURITY_SCAN_DB/snapshot.json" \
        "$OUTPUT/database-snapshot.json"

    echo "PASS: Candidate identity and scan evidence verified"

done < "$OUTPUT/candidates.tsv"

node "$SECURITY/compare-locked-candidates.mjs" \
    "$BUILD/build-execution.json" \
    "$OUTPUT"
