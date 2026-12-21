import fs from 'node:fs';
import assert from 'node:assert/strict';

const inventory = JSON.parse(
  fs.readFileSync('config/security/base-images.json', 'utf8')
);

assert.equal(inventory.schema_version, 1);
assert.equal(inventory.platform, 'linux/arm64');

const expected = [
  'infra/build/python/Dockerfile',
  'infra/build/python-runtime/Dockerfile',
  'infra/build/validation/Dockerfile',
  'infra/build/postgresql/Dockerfile'
];

const validated = [];

for (const image of inventory.images) {
  assert.match(image.reference, /@sha256:[a-f0-9]{64}$/);
  assert.equal(image.package_refresh, 'apk upgrade --no-cache');

  for (const file of image.dockerfiles) {
    const content = fs.readFileSync(file, 'utf8');
    const base = content.match(/^FROM\s+(\S+)/m)?.[1];

    assert.equal(base, image.reference, `Base-image mismatch: ${file}`);
    assert.match(content, /^ARG ALPINE_UPDATES=/m);
    assert.match(content, /^RUN apk upgrade --no-cache/m);

    validated.push(file);
    console.log(`PASS: ${file}`);
  }
}

assert.deepEqual(validated.sort(), expected.sort());

console.log('PASS: Central base-image inventory validated');
