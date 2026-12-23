#!/usr/bin/env bash
set -euo pipefail

# Unexpected execution failures must not be classified
# as explicit vulnerability policy decisions.
trap 'rc=$?; trap - EXIT; if [[ "$rc" -ne 0 ]]; then echo "ERROR: External runtime assessment incomplete" >&2; exit 2; fi' EXIT


cd "$(dirname "$0")/../../.."

OUTPUT="${1:?Evidence directory required}"
: "${SECURITY_SCAN_DB:?Verified database required}"

mkdir -p "$OUTPUT"
OUTPUT="$(cd "$OUTPUT" && pwd)"

node scripts/engineering/validation/external-runtime-images.mjs

node scripts/engineering/security/verify-scan-db.mjs \
  "$SECURITY_SCAN_DB"

cp config/security/external-runtime-images.json \
  "$OUTPUT/inventory.json"

cp "$SECURITY_SCAN_DB/snapshot.json" \
  "$OUTPUT/database-snapshot.json"

git rev-parse HEAD > "$OUTPUT/source-commit.txt"

node --input-type=module - "$OUTPUT" <<'JS'
import fs from 'node:fs';

const output = process.argv[2];

const inventory = JSON.parse(
  fs.readFileSync(`${output}/inventory.json`, 'utf8')
);

fs.writeFileSync(
  `${output}/inventory.tsv`,
  inventory.images.map(image =>
    `${image.id}\t${image.reference}`
  ).join('\n') + '\n'
);
JS

COUNT=0
PASSED=0
BLOCKED=0
ERRORS=0

printf 'image_id\treference\tstatus\n' \
  > "$OUTPUT/results.tsv"

while IFS=$'\t' read -r NAME IMAGE
do
  COUNT=$((COUNT + 1))

  echo "Assessing external runtime image: $NAME"

  STATUS=SCANNER_OR_EVIDENCE_FAILURE

  if docker pull --platform linux/arm64 "$IMAGE" \
      > "$OUTPUT/$NAME-pull.log" 2>&1 &&
     docker image inspect "$IMAGE" \
      > "$OUTPUT/$NAME-identity.json" &&
     node --input-type=module - \
      "$OUTPUT/$NAME-identity.json" "$IMAGE" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const [path, reference] = process.argv.slice(2);

const [image] = JSON.parse(
  fs.readFileSync(path, 'utf8')
);

assert.equal(image.Os, 'linux');
assert.equal(image.Architecture, 'arm64');

const digest = reference.split('@')[1];

assert.ok(
  (image.RepoDigests || []).some(
    item => item.split('@')[1] === digest
  ),
  'Registry digest not established'
);

console.log('PASS: Registry digest and platform verified');
JS
  then

    GATE_EXIT=0

    bash scripts/engineering/security/release-gate.sh \
      "$IMAGE" "$OUTPUT/$NAME.json" \
      > "$OUTPUT/$NAME-scan.log" 2>&1 \
      || GATE_EXIT=$?

    cat "$OUTPUT/$NAME-scan.log"

    case "$GATE_EXIT" in
      0|1)
        if node scripts/engineering/security/evaluate-scan.mjs \
          engineering "$OUTPUT/$NAME.json" \
          > "$OUTPUT/$NAME-evaluation.log" &&
          node scripts/engineering/security/verify-external-image-identity.mjs \
            "$IMAGE" "$NAME" "$OUTPUT" \
            > "$OUTPUT/$NAME-identity-verification.log" 2>&1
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

  printf '%s\t%s\t%s\n' \
    "$NAME" "$IMAGE" "$STATUS" \
    >> "$OUTPUT/results.tsv"

  echo "$NAME: $STATUS"

done < "$OUTPUT/inventory.tsv"

test "$COUNT" -gt 0

node scripts/engineering/security/verify-scan-db.mjs \
  "$SECURITY_SCAN_DB"

node --input-type=module - \
  "$OUTPUT" "$COUNT" "$PASSED" "$BLOCKED" "$ERRORS" <<'JS'
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';

const [directory, total, passed, blocked, errors] =
  process.argv.slice(2);

const summary = {
  schema_version: 1,
  category: 'external-runtime',
  assessed_at: new Date().toISOString(),
  source_commit: fs.readFileSync(
    `${directory}/source-commit.txt`, 'utf8'
  ).trim(),
  images_assessed: Number(total),
  policy_passed: Number(passed),
  policy_blocked: Number(blocked),
  infrastructure_errors: Number(errors),
  publication_authorized: false,
  deployment_authorized: false,
  automatic_remediation_authorized: false
};

assert.equal(
  summary.images_assessed,
  summary.policy_passed +
  summary.policy_blocked +
  summary.infrastructure_errors
);

fs.writeFileSync(
  `${directory}/monitoring-summary.json`,
  JSON.stringify(summary, null, 2) + '\n'
);

const checksums = {};

for (const name of fs.readdirSync(directory).sort()) {
  if (name === 'checksums.json') continue;

  const path = `${directory}/${name}`;

  if (!fs.statSync(path).isFile()) continue;

  checksums[name] = crypto.createHash('sha256')
    .update(fs.readFileSync(path))
    .digest('hex');
}

fs.writeFileSync(
  `${directory}/checksums.json`,
  JSON.stringify(checksums, null, 2) + '\n'
);

console.log(JSON.stringify(summary, null, 2));
JS

if [[ "$ERRORS" -gt 0 ]]; then
  exit 2
fi

if [[ "$BLOCKED" -gt 0 ]]; then
  trap - EXIT
  exit 1
fi

echo "PASS: External runtime security monitoring"
