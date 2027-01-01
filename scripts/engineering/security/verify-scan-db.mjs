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
  now - downloadedAt <= maxAge,
  'Database snapshot is stale'
);

const overdue = now > nextUpdate;
console.log(`Database content age hours: ${((now - updatedAt) / 3600000).toFixed(2)}`);
console.log(`Local snapshot age hours: ${((now - downloadedAt) / 3600000).toFixed(2)}`);
console.log(`Provider deadline status: ${overdue ? 'OVERDUE' : 'NOT_EXCEEDED'}`);
if (overdue) {
  const warning = 'Provider database update deadline exceeded. Using the freshly acquired snapshot; vulnerability intelligence currency is not established.';
  console.warn(process.env.GITHUB_ACTIONS === 'true' ? `::warning::${warning}` : `WARNING: ${warning}`);
}

console.log('PASS: Local database snapshot freshness verified');


console.log('PASS: Database snapshot integrity verified');
