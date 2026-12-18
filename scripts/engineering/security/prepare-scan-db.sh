#!/usr/bin/env bash
set -euo pipefail

CACHE="${1:?Database directory required}"

mkdir -p "$CACHE"
CACHE="$(cd "$CACHE" && pwd)"

SCANNER="aquasec/trivy@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"

if [[ -e "$CACHE/db/trivy.db" ]]; then
  echo "ERROR: Database directory must be fresh"
  exit 1
fi

docker run --user "$(id -u):$(id -g)" --rm \
  -v "$CACHE:/cache" \
  "$SCANNER" image \
  --cache-dir /cache \
  --download-db-only

test -s "$CACHE/db/trivy.db"
test -s "$CACHE/db/metadata.json"

node --input-type=module - "$CACHE" <<'JS'
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';

const directory = process.argv[2];

const metadata = JSON.parse(fs.readFileSync(
  `${directory}/db/metadata.json`, 'utf8'
));

assert.ok(metadata.UpdatedAt);
assert.ok(Number.isFinite(Date.parse(metadata.UpdatedAt)));

const hash = crypto.createHash('sha256')
  .update(fs.readFileSync(`${directory}/db/trivy.db`))
  .digest('hex');

const snapshot = {
  schema_version: 1,
  databaseSha256: hash,
  metadata
};

fs.writeFileSync(
  `${directory}/snapshot.json`,
  JSON.stringify(snapshot, null, 2) + '\n'
);

console.log(JSON.stringify(snapshot, null, 2));
console.log('PASS: Vulnerability database snapshot prepared');
JS
