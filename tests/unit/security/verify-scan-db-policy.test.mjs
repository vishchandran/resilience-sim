import test from 'node:test';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const validator = path.resolve('scripts/engineering/security/verify-scan-db.mjs');
const iso = offset => new Date(Date.now() + offset).toISOString();

function fixture({ updated = -4 * 3600000, downloaded = -3600000, next = 3600000, tamper = false, missing = false } = {}) {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), 'sec004-db-'));
  fs.mkdirSync(path.join(directory, 'db'));
  const bytes = Buffer.from('deterministic trivy database');
  fs.writeFileSync(path.join(directory, 'db/trivy.db'), tamper ? Buffer.from('tampered') : bytes);
  const metadata = { Version: 2, UpdatedAt: updated === 'invalid' ? updated : iso(updated), DownloadedAt: iso(downloaded), NextUpdate: iso(next) };
  if (!missing) fs.writeFileSync(path.join(directory, 'db/metadata.json'), JSON.stringify(metadata));
  fs.writeFileSync(path.join(directory, 'snapshot.json'), JSON.stringify({
    schema_version: 1, databaseSha256: crypto.createHash('sha256').update(bytes).digest('hex'), metadata
  }));
  return directory;
}

function run(directory) {
  return spawnSync(process.execPath, [validator, directory], { encoding: 'utf8' });
}

test('fresh content passes without warning', () => {
  const result = run(fixture());
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /PASS: Local database snapshot freshness verified/);
  assert.match(result.stdout, /Provider deadline status: NOT_EXCEEDED/);
});

test('old content with fresh local snapshot passes and warns when provider deadline is exceeded', () => {
  const result = run(fixture({ updated: -36 * 3600000, next: -3600000 }));
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stderr, /Provider database update deadline exceeded/);
  assert.match(result.stdout, /Provider deadline status: OVERDUE/);
});

test('local snapshot older than 24 hours still fails', () => {
  const result = run(fixture({ downloaded: -25 * 3600000 }));
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /Database snapshot is stale/);
});

test('integrity, metadata, timestamp and missing-file controls remain fail closed', () => {
  for (const directory of [fixture({ tamper: true }), fixture({ missing: true }), fixture({ updated: 'invalid' })]) {
    const result = run(directory);
    assert.notEqual(result.status, 0);
  }
});
