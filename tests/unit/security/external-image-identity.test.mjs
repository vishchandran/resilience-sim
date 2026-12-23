import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import test from 'node:test';

import {
  verifyManifest,
  resolveArm64,
  verifyIdentity
} from '../../../scripts/engineering/security/verify-external-image-identity.mjs';

const digest = character =>
  'sha256:' + character.repeat(64);

const reference =
  'otel/opentelemetry-collector@' + digest('a');

const manifest = {
  schemaVersion: 2,
  config: { digest: digest('b') }
};

const identity = {
  Os: 'linux',
  Architecture: 'arm64',
  RepoDigests: [reference]
};

const report = {
  SchemaVersion: 2,
  ArtifactType: 'container_image',
  Metadata: { ImageID: digest('b') }
};

const bytes = Buffer.from(JSON.stringify(manifest));

const actualDigest = 'sha256:' +
  crypto.createHash('sha256').update(bytes).digest('hex');

test('Accept verified manifest bytes', () => {
  assert.deepEqual(
    verifyManifest(bytes, actualDigest),
    manifest
  );
});

test('Reject altered manifest bytes', () => {
  assert.throws(
    () => verifyManifest(
      Buffer.concat([bytes, Buffer.from(' ')]),
      actualDigest
    ),
    /Registry manifest digest mismatch/
  );
});

test('Resolve ARM64 from multi-platform index', () => {
  assert.equal(
    resolveArm64({
      manifests: [
        {
          platform: { os: 'linux', architecture: 'amd64' },
          digest: digest('c')
        },
        {
          platform: { os: 'linux', architecture: 'arm64' },
          digest: digest('d')
        }
      ]
    }, digest('a')),
    digest('d')
  );
});

test('Accept direct platform manifest', () => {
  assert.equal(
    resolveArm64(manifest, digest('a')),
    digest('a')
  );
});

test('Reject missing ARM64 manifest', () => {
  assert.throws(
    () => resolveArm64({
      manifests: []
    }, digest('a')),
    /Expected exactly one/
  );
});

test('Reject ambiguous ARM64 manifests', () => {
  const entry = {
    platform: { os: 'linux', architecture: 'arm64' },
    digest: digest('d')
  };

  assert.throws(
    () => resolveArm64({
      manifests: [entry, entry]
    }, digest('a')),
    /Expected exactly one/
  );
});

test('Accept matching scanner configuration identity', () => {
  assert.equal(
    verifyIdentity(reference, identity, manifest, report),
    digest('b')
  );
});

test('Reject incorrect scanner configuration identity', () => {
  assert.throws(
    () => verifyIdentity(reference, identity, manifest, {
      ...report,
      Metadata: { ImageID: digest('e') }
    }),
    /Scanner configuration identity mismatch/
  );
});

test('Reject incorrect architecture', () => {
  assert.throws(
    () => verifyIdentity(reference, {
      ...identity,
      Architecture: 'amd64'
    }, manifest, report)
  );
});

test('Reject incorrect operating system', () => {
  assert.throws(
    () => verifyIdentity(reference, {
      ...identity,
      Os: 'windows'
    }, manifest, report)
  );
});

test('Reject missing registered repository digest', () => {
  assert.throws(
    () => verifyIdentity(reference, {
      ...identity,
      RepoDigests: []
    }, manifest, report),
    /Registered repository digest missing/
  );
});

test('Reject incorrect scanner artifact type', () => {
  assert.throws(
    () => verifyIdentity(reference, identity, manifest, {
      ...report,
      ArtifactType: 'filesystem'
    })
  );
});
