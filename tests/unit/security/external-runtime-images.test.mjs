import fs from 'node:fs';
import assert from 'node:assert/strict';
import test from 'node:test';

import {
  validateInventory,
  validateResolvedCompose
} from '../../../scripts/engineering/validation/external-runtime-images.mjs';

const source = JSON.parse(
  fs.readFileSync(
    'config/security/external-runtime-images.json',
    'utf8'
  )
);

const fresh = () => structuredClone(source);

const readFile = path =>
  fs.readFileSync(path, 'utf8');

function reject(name, mutate, reader = readFile) {
  test(name, () => {
    const inventory = fresh();
    mutate(inventory);

    assert.throws(() =>
      validateInventory(inventory, reader)
    );
  });
}

test('Accept valid external runtime inventory', () => {
  const images = validateInventory(
    fresh(), readFile
  );

  assert.equal(images.length, source.images.length);
});

reject('Reject unsupported schema', inventory => {
  inventory.schema_version = 999;
});

reject('Reject incorrect architecture', inventory => {
  inventory.platform = 'linux/amd64';
});

reject('Reject empty inventory', inventory => {
  inventory.images = [];
});

reject('Reject duplicate image ID', inventory => {
  inventory.images.push(
    structuredClone(inventory.images[0])
  );
});

reject('Reject duplicate image reference', inventory => {
  const duplicate = structuredClone(inventory.images[0]);
  duplicate.id = 'duplicate-collector';
  inventory.images.push(duplicate);
});

reject('Reject mutable image tag', inventory => {
  inventory.images[0].reference =
    'otel/opentelemetry-collector:latest';
});

reject('Reject invalid digest', inventory => {
  inventory.images[0].reference =
    'otel/opentelemetry-collector@sha256:123';
});

reject('Reject internally managed image', inventory => {
  inventory.images[0].reference =
    'ghcr.io/vishchandran/resilience-sim/reference-service@sha256:' +
    'a'.repeat(64);
});

reject('Reject disabled monitoring', inventory => {
  inventory.images[0].monitoring = 'disabled';
});

reject('Reject unsupported remediation method', inventory => {
  inventory.images[0].remediation = 'automatic-deployment';
});

reject(
  'Reject runtime reference mismatch',
  () => {},
  path => path === source.images[0].reference_file
    ? 'otel/opentelemetry-collector:latest'
    : readFile(path)
);

reject('Reject missing Compose service', inventory => {
  inventory.images[0].compose_service =
    'nonexistent-service';
});

reject('Reject invalid reference file path', inventory => {
  inventory.images[0].reference_file =
    '../../unauthorized.txt';
});

reject('Reject invalid Compose file path', inventory => {
  inventory.images[0].compose_file =
    '../../unauthorized.yaml';
});

function resolvedConfiguration() {
  const image = source.images[0];

  return {
    services: {
      [image.compose_service]: {
        image: image.reference,
        platform: source.platform
      }
    }
  };
}

test('Accept matching resolved Compose configuration', () => {
  assert.equal(
    validateResolvedCompose(
      source,
      source.images[0],
      resolvedConfiguration()
    ),
    true
  );
});

test('Reject resolved Compose image mismatch', () => {
  const image = source.images[0];
  const compose = resolvedConfiguration();

  compose.services[image.compose_service].image =
    'otel/opentelemetry-collector:latest';

  assert.throws(
    () => validateResolvedCompose(source, image, compose),
    /Resolved image mismatch/
  );
});

test('Reject resolved Compose platform mismatch', () => {
  const image = source.images[0];
  const compose = resolvedConfiguration();

  compose.services[image.compose_service].platform =
    'linux/amd64';

  assert.throws(
    () => validateResolvedCompose(source, image, compose),
    /Resolved platform mismatch/
  );
});

test('Reject missing resolved Compose service', () => {
  assert.throws(
    () => validateResolvedCompose(
      source,
      source.images[0],
      { services: {} }
    ),
    /Resolved Compose service missing/
  );
});
