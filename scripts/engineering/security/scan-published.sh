#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../../.."

OUTPUT="${1:?Evidence directory required}"
: "${SECURITY_SCAN_DB:?Shared database required}"

mkdir -p "$OUTPUT"
OUTPUT="$(cd "$OUTPUT" && pwd)"

node --input-type=module - "$OUTPUT" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const directory = process.argv[2];

const expected = [
  'reference-service',
  'python-runtime',
  'validation-probe'
];

const entries = fs.readdirSync('config/releases')
  .filter(name => name.endsWith('.json'))
  .map(name => JSON.parse(fs.readFileSync(
    `config/releases/${name}`, 'utf8'
  )));

assert.equal(entries.length, expected.length);

assert.deepEqual(
  entries.map(item => item.service).sort(),
  expected.sort()
);

for (const entry of entries) {
  assert.equal(entry.architecture, 'linux/arm64');

  assert.ok(entry.image.startsWith(
    `ghcr.io/vishchandran/resilience-sim/${entry.service}@sha256:`
  ));

  assert.match(entry.image, /@sha256:[a-f0-9]{64}$/);
}

fs.writeFileSync(
  `${directory}/inventory.json`,
  JSON.stringify(entries, null, 2) + '\n'
);

fs.writeFileSync(
  `${directory}/inventory.tsv`,
  entries.map(item =>
    `${item.service}\t${item.image}`
  ).join('\n') + '\n'
);
JS

while IFS=$'\t' read -r service image
do
  echo "Scanning published image: $service"

  docker pull --platform linux/arm64 "$image"

  test "$(docker image inspect \
    --format '{{.Os}}/{{.Architecture}}' "$image")" \
    = "linux/arm64"

  REPORT="$OUTPUT/$service.json"

  rm -f "$REPORT"

  GATE_EXIT=0

  bash scripts/engineering/security/release-gate.sh \
    "$image" "$REPORT" \
    > "$OUTPUT/$service-scan.log" 2>&1 \
    || GATE_EXIT=$?

  node scripts/engineering/security/evaluate-scan.mjs \
    engineering "$REPORT" \
    > "$OUTPUT/$service-evaluation.log"

  node --input-type=module - \
    "$REPORT" "$GATE_EXIT" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const report = JSON.parse(fs.readFileSync(
  process.argv[2], 'utf8'
));

assert.equal(report.SchemaVersion, 2);
assert.equal(report.ArtifactType, 'container_image');
assert.ok(report.Results.length > 0);

const count = report.Results.flatMap(
  item => item.Vulnerabilities || []
).length;

assert.equal(
  Number(process.argv[3]),
  count ? 1 : 0
);

console.log(`Published findings: ${count}`);
JS

  node scripts/engineering/security/verify-scan-db.mjs \
    "$SECURITY_SCAN_DB"

done < "$OUTPUT/inventory.tsv"

echo "PASS: Published immutable image scanning"
