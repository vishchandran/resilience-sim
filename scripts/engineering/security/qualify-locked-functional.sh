#!/usr/bin/env bash
set -Eeuo pipefail

SECURITY="$(cd "$(dirname "$0")" && pwd -P)"
ROOT="$(cd "$SECURITY/../../.." && pwd -P)"

[[ $# -eq 3 ]] || exit 64

BUILD="$1"
TARGET="$2"
OUTPUT="$3"

[[ "${SEC004_OPERATIONAL_MODE:-}" == "qualify" ]] || exit 78

test -s "$BUILD"
test -s "$TARGET"
test ! -e "$OUTPUT"

mkdir -m 700 "$OUTPUT"

OUTPUT="$(cd "$OUTPUT" && pwd -P)"

node --input-type=module - "$BUILD" "$TARGET" \
    > "$OUTPUT/candidates.tsv" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const [buildFile, targetFile] = process.argv.slice(2);

const build = JSON.parse(fs.readFileSync(buildFile));
const target = JSON.parse(fs.readFileSync(targetFile));

assert.equal(build.schema_version, 1);
assert.equal(build.buildExecution, 'PASS');
assert.equal(build.platform, 'linux/arm64');
assert.equal(build.mode, 'ENGINEERING_QUALIFICATION');

assert.equal(target.schema_version, 1);
assert.equal(target.platform, 'linux/arm64');
assert.equal(target.securityQualification, 'PASS');
assert.equal(target.targetedVulnerabilityVerification, 'PASS');
assert.equal(target.package, 'sqlite-libs');

for (const record of [build, target]) {
  for (const key of [
    'prAuthorized',
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(record[key], false);
  }
}

assert.ok(build.images.length > 0);

const components = build.images.map(item => item.component);

assert.equal(new Set(components).size, components.length);

assert.deepEqual(
  [...components].sort(),
  [...target.affectedComponents].sort()
);

for (const image of build.images) {
  assert.ok([
    'python-runtime',
    'reference-service'
  ].includes(image.component));

  assert.equal(image.identityType, 'local-image-id');
  assert.equal(image.platform, 'linux/arm64');
  assert.equal(image.build, 'PASS');
  assert.equal(image.installedPackageValidation, 'PASS');
  assert.equal(image.runtimeSmokeValidation, 'PASS');

  assert.match(image.identity, /^sha256:[a-f0-9]{64}$/);

  const occurrences = target.occurrences.filter(
    item => item.component === image.component
  );

  assert.ok(occurrences.length > 0);

  for (const occurrence of occurrences) {
    assert.equal(occurrence.candidateIdentity, image.identity);
    assert.equal(occurrence.result, 'RESOLVED');
  }

  console.log([
    image.component,
    image.identity
  ].join('\t'));
}
JS

test -s "$OUTPUT/candidates.tsv"

while IFS=$'\t' read -r component identity
do
    echo "=== Functional qualification: $component ==="

    test "$(docker image inspect "$identity" \
        --format '{{.Id}} {{.Os}}/{{.Architecture}}')" \
        = "$identity linux/arm64"

    docker run --rm -i \
        --platform linux/arm64 \
        --network none \
        --read-only \
        --tmpfs /tmp:rw,noexec,nosuid,nodev,size=32m,mode=1777 \
        --memory 64m \
        --memory-swap 64m \
        --cpus 1 \
        --cap-drop ALL \
        --security-opt no-new-privileges:true \
        --user 10001:10001 \
        -e PYTHONDONTWRITEBYTECODE=1 \
        --entrypoint python \
        "$identity" - \
        < "$ROOT/tests/functional/security/sqlite-runtime-regression.py" \
        > "$OUTPUT/$component-functional.log" 2>&1 || {
            tail -n 30 "$OUTPUT/$component-functional.log"
            exit 1
        }

    grep -Fxq \
        'PASS: SQLite runtime functional regression — 10/10' \
        "$OUTPUT/$component-functional.log"

    echo "PASS: Exact candidate SQLite functional regression"

done < "$OUTPUT/candidates.tsv"

node --input-type=module - "$BUILD" "$OUTPUT" <<'JS'
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';

const [buildFile, output] = process.argv.slice(2);
const build = JSON.parse(fs.readFileSync(buildFile));

const results = build.images.map(image => {
  const log = fs.readFileSync(
    path.join(output, `${image.component}-functional.log`),
    'utf8'
  );

  assert.ok(log.split('\n').includes(
    'PASS: SQLite runtime functional regression — 10/10'
  ));

  return {
    component: image.component,
    candidateIdentity: image.identity,
    checksPassed: 10,
    checksRequired: 10,
    sqliteFunctionalRegression: 'PASS'
  };
});

const result = {
  schema_version: 1,
  platform: 'linux/arm64',
  mode: 'ENGINEERING_QUALIFICATION',
  results,
  candidateBoundSQLiteRegression: 'PASS',
  fullFunctionalRegression: 'PENDING',
  integrationQualification: 'PENDING',
  capacityQualification: 'PENDING',
  recoveryQualification: 'PENDING',
  prAuthorized: false,
  mergeAuthorized: false,
  publicationAuthorized: false,
  deploymentAuthorized: false,
  issueClosureAuthorized: false
};

fs.writeFileSync(
  path.join(output, 'functional-qualification.json'),
  JSON.stringify(result, null, 2) + '\n',
  { flag: 'wx' }
);

console.log(JSON.stringify(result, null, 2));
JS
