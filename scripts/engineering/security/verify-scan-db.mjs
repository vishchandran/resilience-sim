import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';

const directory = process.argv[2];

assert.ok(directory);

const snapshot = JSON.parse(fs.readFileSync(
  `${directory}/snapshot.json`, 'utf8'
));

assert.equal(snapshot.schema_version, 1);

const hash = crypto.createHash('sha256')
  .update(fs.readFileSync(`${directory}/db/trivy.db`))
  .digest('hex');

assert.equal(hash, snapshot.databaseSha256);

const metadata = JSON.parse(fs.readFileSync(
  `${directory}/db/metadata.json`, 'utf8'
));

assert.deepEqual(metadata, snapshot.metadata);

const now = Date.now();
const updatedAt = Date.parse(metadata.UpdatedAt);
const downloadedAt = Date.parse(metadata.DownloadedAt);
const nextUpdate = Date.parse(metadata.NextUpdate);

assert.ok(Number.isFinite(updatedAt));
assert.ok(Number.isFinite(downloadedAt));
assert.ok(Number.isFinite(nextUpdate));

const maxAge = 24 * 60 * 60 * 1000;
const clockTolerance = 5 * 60 * 1000;

assert.ok(
  updatedAt <= now + clockTolerance,
  'Database update timestamp is in the future'
);

assert.ok(
  downloadedAt <= now + clockTolerance,
  'Database download timestamp is in the future'
);

assert.ok(
  now - updatedAt <= maxAge,
  'Vulnerability database is stale'
);

assert.ok(
  now - downloadedAt <= maxAge,
  'Database snapshot is stale'
);

assert.ok(
  now <= nextUpdate,
  'Database update deadline exceeded'
);

console.log('PASS: Database freshness verified');


console.log('PASS: Database snapshot integrity verified');
