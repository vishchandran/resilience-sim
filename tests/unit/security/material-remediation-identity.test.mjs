import test from 'node:test';
import assert from 'node:assert/strict';

import {
  identifyMaterialRemediationInputs
} from '../../../scripts/engineering/security/remediation-input-identity.mjs';

const digest = character =>
  'sha256:' + character.repeat(64);

function input() {
  return {
    schema_version: 1,
    platform: 'linux/arm64',
    component: 'python-runtime',
    sourceCommit: 'a'.repeat(40),
    strategy: 'PACKAGE_REBUILD',
    image: {
      repository: 'docker.io/library/python',
      manifestDigest: digest('b')
    },
    packages: [{
      name: 'sqlite-libs',
      architecture: 'aarch64',
      version: '3.54.1-r2',
      artifactDigest: digest('c'),
      repositorySnapshotDigest: digest('d')
    }]
  };
}

function identify(data = input(), build = digest('e')) {
  return identifyMaterialRemediationInputs(data, build);
}

test('unrelated source revision does not change material identity', () => {
  const first = identify();
  const second = identify({
    ...input(),
    sourceCommit: 'f'.repeat(40)
  });

  assert.equal(first.fingerprint, second.fingerprint);
  assert.notEqual(first.sourceCommit, second.sourceCommit);
});

test('changed build definition changes material identity', () => {
  assert.notEqual(
    identify().fingerprint,
    identify(input(), digest('f')).fingerprint
  );
});

test('changed package artifact changes material identity', () => {
  const modified = input();
  modified.packages[0].artifactDigest = digest('f');

  assert.notEqual(
    identify().fingerprint,
    identify(modified).fingerprint
  );
});

test('changed base image changes material identity', () => {
  const modified = input();
  modified.image.manifestDigest = digest('f');

  assert.notEqual(
    identify().fingerprint,
    identify(modified).fingerprint
  );
});

test('changed repository snapshot changes material identity', () => {
  const modified = input();
  modified.packages[0].repositorySnapshotDigest = digest('f');

  assert.notEqual(
    identify().fingerprint,
    identify(modified).fingerprint
  );
});

test('missing build definition digest rejected', () => {
  assert.throws(() =>
    identifyMaterialRemediationInputs(input(), '')
  );
});

test('material fingerprint does not authorize execution', () => {
  const result = identify();

  for (const field of [
    'materialInputsVerified',
    'executionAuthorized',
    'prAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized'
  ]) {
    assert.equal(result[field], false);
  }
});
