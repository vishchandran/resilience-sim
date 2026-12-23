#!/usr/bin/env bash
set -euo pipefail

trap 'rc=$?; trap - EXIT; if [[ "$rc" -ne 0 ]]; then echo "ERROR: External candidate assessment incomplete" >&2; exit 2; fi' EXIT

DISCOVERY="${1:?Discovery report required}"
OUTPUT="${2:?Assessment evidence directory required}"

: "${SECURITY_SCAN_DB:?Verified database required}"

DISCOVERY="$(cd "$(dirname "$DISCOVERY")" && pwd)/$(basename "$DISCOVERY")"

mkdir -p "$OUTPUT"
OUTPUT="$(cd "$OUTPUT" && pwd)"

cd "$(dirname "$0")/../../.."

SECURITY="$PWD/scripts/engineering/security"

node "$SECURITY/verify-scan-db.mjs" "$SECURITY_SCAN_DB"

cp "$DISCOVERY" "$OUTPUT/discovery.json"

cp config/security/external-qualification-candidates.json \
  "$OUTPUT/inventory.json"

cp "$SECURITY_SCAN_DB/snapshot.json" \
  "$OUTPUT/database-snapshot.json"

git rev-parse HEAD > "$OUTPUT/source-commit.txt"

node --input-type=module - "$OUTPUT" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

import {
  compareVersions
} from './scripts/engineering/security/discover-external-candidates.mjs';

const directory = process.argv[2];

const read = name => JSON.parse(
  fs.readFileSync(`${directory}/${name}`, 'utf8')
);

const inventory = read('inventory.json');
const discovery = read('discovery.json');

assert.equal(inventory.schema_version, 1);
assert.equal(discovery.schema_version, 1);
assert.equal(inventory.platform, 'linux/arm64');
assert.equal(discovery.platform, 'linux/arm64');

assert.equal(
  discovery.source_commit,
  fs.readFileSync(
    `${directory}/source-commit.txt`, 'utf8'
  ).trim()
);

for (const report of [inventory, discovery]) {
  for (const field of [
    'publication_authorized',
    'deployment_authorized',
    'automatic_remediation_authorized',
    'issue_closure_authorized'
  ]) {
    assert.equal(report[field], false);
  }
}

assert.ok(inventory.candidates.length > 0);

assert.equal(
  inventory.candidates.length,
  discovery.candidates.length
);

const ids = new Set();
const rows = [];

for (const candidate of inventory.candidates) {
  assert.match(candidate.id, /^[a-z0-9-]+$/);
  assert.ok(!ids.has(candidate.id));
  ids.add(candidate.id);

  assert.equal(candidate.qualification_status, 'PENDING');

  const matches = discovery.candidates.filter(
    item => item.id === candidate.id
  );

  assert.equal(matches.length, 1);

  const item = matches[0];

  assert.equal(item.publication_authorized, false);

  if (item.status === 'DISCOVERY_FAILED') {
    assert.equal(typeof item.error, 'string');
    assert.ok(item.error.length > 0);

    rows.push([
      candidate.id,
      candidate.baseline_version,
      candidate.baseline_reference,
      'DISCOVERY_FAILED'
    ].join('\t'));

    continue;
  }

  assert.equal(item.status, 'DISCOVERED');
  assert.equal(item.security_assessment, 'PENDING');

  assert.equal(
    item.baseline_reference,
    candidate.baseline_reference
  );

  assert.equal(
    item.baseline_version,
    candidate.baseline_version
  );

  assert.ok(
    compareVersions(
      item.selected_version,
      candidate.baseline_version
    ) >= 0
  );

  const family = candidate.release_family.split('.');

  assert.equal(
    item.selected_version.split('.')
      .slice(0, family.length).join('.'),
    candidate.release_family
  );

  assert.match(
    item.registry_digest,
    /^sha256:[a-f0-9]{64}$/
  );

  assert.equal(
    item.reference,
    `${candidate.image_repository}@${item.registry_digest}`
  );

  for (const digest of [
    item.arm64_manifest_digest,
    item.configuration_digest
  ]) {
    assert.match(digest, /^sha256:[a-f0-9]{64}$/);
  }

  rows.push([
    item.id,
    item.selected_version,
    item.reference,
    'DISCOVERED'
  ].join('\t'));
}

fs.writeFileSync(
  `${directory}/candidates.tsv`,
  rows.join('\n') + '\n'
);

console.log('PASS: Discovery and candidate inventory validated');
JS

COUNT=0
PASSED=0
BLOCKED=0
ERRORS=0
DISCOVERY_ERRORS=0

printf 'image_id\tversion\treference\tstatus\n' \
  > "$OUTPUT/results.tsv"

while IFS=$'\t' read -r NAME VERSION IMAGE DISCOVERY_STATUS
do
  if [[ "$DISCOVERY_STATUS" == "DISCOVERY_FAILED" ]]; then
    DISCOVERY_ERRORS=$((DISCOVERY_ERRORS + 1))

    printf '%s\t%s\t%s\t%s\n' \
      "$NAME" "$VERSION" "$IMAGE" "DISCOVERY_FAILED" \
      >> "$OUTPUT/results.tsv"

    echo "$NAME: DISCOVERY_FAILED"
    continue
  fi

  test "$DISCOVERY_STATUS" = "DISCOVERED"

  COUNT=$((COUNT + 1))

  printf '\n=== Assessing %s %s ===\n' "$NAME" "$VERSION"

  STATUS=SCANNER_OR_EVIDENCE_FAILURE

  if docker pull --platform linux/arm64 "$IMAGE" \
       > "$OUTPUT/$NAME-pull.log" 2>&1 &&
     docker image inspect "$IMAGE" \
       > "$OUTPUT/$NAME-identity.json"
  then

    GATE_EXIT=0

    bash "$SECURITY/release-gate.sh" \
      "$IMAGE" "$OUTPUT/$NAME.json" \
      > "$OUTPUT/$NAME-scan.log" 2>&1 \
      || GATE_EXIT=$?

    cat "$OUTPUT/$NAME-scan.log"

    case "$GATE_EXIT" in
      0|1)
        if node "$SECURITY/evaluate-scan.mjs" \
             engineering "$OUTPUT/$NAME.json" \
             > "$OUTPUT/$NAME-evaluation.log" &&
           node "$SECURITY/verify-external-image-identity.mjs" \
             "$IMAGE" "$NAME" "$OUTPUT" \
             > "$OUTPUT/$NAME-identity-verification.log" 2>&1 &&
           node --input-type=module - \
             "$OUTPUT" "$NAME" "$GATE_EXIT" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const [directory, name, gateExit] = process.argv.slice(2);

const read = file => JSON.parse(
  fs.readFileSync(`${directory}/${file}`, 'utf8')
);

const discovery = read('discovery.json')
  .candidates.find(item => item.id === name);

const mapping = read(`${name}-identity-mapping.json`);
const report = read(`${name}.json`);

assert.equal(mapping.verified, true);
assert.equal(mapping.platform, 'linux/arm64');

assert.equal(
  mapping.registry_digest,
  discovery.registry_digest
);

assert.equal(
  mapping.arm64_manifest_digest,
  discovery.arm64_manifest_digest
);

assert.equal(
  mapping.configuration_digest,
  discovery.configuration_digest
);

assert.ok(
  [
    mapping.registry_digest,
    mapping.arm64_manifest_digest,
    mapping.configuration_digest
  ].includes(mapping.docker_image_id),
  'Docker image ID is outside the verified identity chain'
);

assert.equal(
  mapping.scanner_image_id,
  mapping.configuration_digest
);

assert.equal(report.SchemaVersion, 2);
assert.equal(report.ArtifactType, 'container_image');
assert.ok(Array.isArray(report.Results));
assert.ok(report.Results.length > 0);

const findings = report.Results.reduce(
  (total, target) =>
    total + (target.Vulnerabilities || []).length,
  0
);

assert.equal(Number(gateExit), findings ? 1 : 0);

console.log(`PASS: Image identity and gate consistency`);
console.log(`Findings: ${findings}`);
JS
        then
          if [[ "$GATE_EXIT" -eq 0 ]]; then
            STATUS=POLICY_PASS
          else
            STATUS=POLICY_BLOCKED
          fi
        fi
        ;;
    esac
  fi

  case "$STATUS" in
    POLICY_PASS)
      PASSED=$((PASSED + 1))
      ;;
    POLICY_BLOCKED)
      BLOCKED=$((BLOCKED + 1))
      ;;
    *)
      ERRORS=$((ERRORS + 1))
      ;;
  esac

  printf '%s\t%s\t%s\t%s\n' \
    "$NAME" "$VERSION" "$IMAGE" "$STATUS" \
    >> "$OUTPUT/results.tsv"

  echo "$NAME: $STATUS"

done < "$OUTPUT/candidates.tsv"

node "$SECURITY/verify-scan-db.mjs" "$SECURITY_SCAN_DB"

node --input-type=module - \
  "$OUTPUT" "$COUNT" "$PASSED" "$BLOCKED" "$ERRORS" "$DISCOVERY_ERRORS" <<'JS'
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';

const [
  directory, total, passed, blocked, errors, discoveryErrors
] = process.argv.slice(2);

const inventory = JSON.parse(fs.readFileSync(
  `${directory}/inventory.json`, 'utf8'
));

const summary = {
  schema_version: 1,
  category: 'external-image-qualification',
  assessed_at: new Date().toISOString(),
  source_commit: fs.readFileSync(
    `${directory}/source-commit.txt`, 'utf8'
  ).trim(),
  platform: 'linux/arm64',
  candidates_registered: inventory.candidates.length,
  images_assessed: Number(total),
  discovery_errors: Number(discoveryErrors),
  policy_passed: Number(passed),
  policy_blocked: Number(blocked),
  infrastructure_errors: Number(errors),
  runtime_qualification_completed: false,
  publication_authorized: false,
  deployment_authorized: false,
  automatic_remediation_authorized: false,
  issue_closure_authorized: false
};

assert.equal(
  summary.images_assessed + summary.discovery_errors,
  inventory.candidates.length
);

assert.equal(
  summary.images_assessed,
  summary.policy_passed +
  summary.policy_blocked +
  summary.infrastructure_errors
);

fs.writeFileSync(
  `${directory}/qualification-summary.json`,
  JSON.stringify(summary, null, 2) + '\n'
);

const checksums = {};

for (const name of fs.readdirSync(directory).sort()) {
  if (name === 'checksums.json') continue;

  const file = `${directory}/${name}`;

  if (!fs.statSync(file).isFile()) continue;

  checksums[name] = crypto.createHash('sha256')
    .update(fs.readFileSync(file))
    .digest('hex');
}

fs.writeFileSync(
  `${directory}/checksums.json`,
  JSON.stringify(checksums, null, 2) + '\n'
);

console.log(JSON.stringify(summary, null, 2));
JS

if [[ "$ERRORS" -gt 0 || "$DISCOVERY_ERRORS" -gt 0 ]]; then
  exit 2
fi

echo "PASS: External candidate assessment completed"
echo "NOTE: Policy-blocked candidates remain unqualified"
