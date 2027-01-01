import test from 'node:test';
import assert from 'node:assert/strict';

import {
  identifyRemediationInputs
} from '../../../scripts/engineering/security/remediation-input-identity.mjs';

const sha = character =>
  'sha256:' + character.repeat(64);

function pkg(overrides = {}) {
  return {
    name: 'sqlite-libs',
    version: '3.54.1-r2',
    architecture: 'aarch64',
    artifactDigest: sha('b'),
    repositorySnapshotDigest: sha('c'),
    ...overrides
  };
}

function input(overrides = {}) {
  return {
    schema_version: 1,
    platform: 'linux/arm64',
    component: 'python-runtime',
    sourceCommit: 'a'.repeat(40),
    strategy: 'PACKAGE_REBUILD',
    image: {
      repository: 'docker.io/library/python',
      manifestDigest: sha('a')
    },
    packages: [pkg()],
    ...overrides
  };
}

test('identical inputs produce identical fingerprints', () => {
  assert.equal(
    identifyRemediationInputs(input()).fingerprint,
    identifyRemediationInputs(input()).fingerprint
  );
});

test('package order does not change fingerprint', () => {
  const packages = [
    pkg(),
    pkg({ name: 'busybox' })
  ];

  assert.equal(
    identifyRemediationInputs(input({
      packages
    })).fingerprint,
    identifyRemediationInputs(input({
      packages: [...packages].reverse()
    })).fingerprint
  );
});

test('package version change changes fingerprint', () => {
  assert.notEqual(
    identifyRemediationInputs(input()).fingerprint,
    identifyRemediationInputs(input({
      packages: [pkg({ version: '3.54.1-r3' })]
    })).fingerprint
  );
});

test('package artifact change changes fingerprint', () => {
  assert.notEqual(
    identifyRemediationInputs(input()).fingerprint,
    identifyRemediationInputs(input({
      packages: [pkg({ artifactDigest: sha('d') })]
    })).fingerprint
  );
});

test('repository snapshot change changes fingerprint', () => {
  assert.notEqual(
    identifyRemediationInputs(input()).fingerprint,
    identifyRemediationInputs(input({
      packages: [
        pkg({ repositorySnapshotDigest: sha('d') })
      ]
    })).fingerprint
  );
});

test('source commit change changes fingerprint', () => {
  assert.notEqual(
    identifyRemediationInputs(input()).fingerprint,
    identifyRemediationInputs(input({
      sourceCommit: 'b'.repeat(40)
    })).fingerprint
  );
});

test('component identity changes fingerprint', () => {
  assert.notEqual(
    identifyRemediationInputs(input()).fingerprint,
    identifyRemediationInputs(input({
      component: 'reference-service'
    })).fingerprint
  );
});

test('mutable image reference rejected', () => {
  assert.throws(() => identifyRemediationInputs(input({
    image: {
      repository: 'docker.io/library/python',
      manifestDigest: 'latest'
    }
  })));
});

test('missing package artifact digest rejected', () => {
  assert.throws(() => identifyRemediationInputs(input({
    packages: [pkg({ artifactDigest: undefined })]
  })));
});

test('missing repository snapshot rejected', () => {
  assert.throws(() => identifyRemediationInputs(input({
    packages: [
      pkg({ repositorySnapshotDigest: undefined })
    ]
  })));
});

test('duplicate package rejected', () => {
  assert.throws(() => identifyRemediationInputs(input({
    packages: [pkg(), pkg()]
  })));
});

test('incorrect package architecture rejected', () => {
  assert.throws(() => identifyRemediationInputs(input({
    packages: [pkg({ architecture: 'x86_64' })]
  })));
});

test('package rebuild without package inputs rejected', () => {
  assert.throws(() => identifyRemediationInputs(input({
    packages: []
  })));
});

test('official image can have no package overrides', () => {
  assert.ok(identifyRemediationInputs(input({
    strategy: 'OFFICIAL_IMAGE',
    packages: []
  })).fingerprint);
});

test('self-managed build requires build input identity', () => {
  assert.throws(() => identifyRemediationInputs(input({
    strategy: 'SELF_MANAGED',
    packages: []
  })));
});

test('self-managed build input digest accepted', () => {
  assert.ok(identifyRemediationInputs(input({
    strategy: 'SELF_MANAGED',
    packages: [],
    buildInputsDigest: sha('e')
  })).fingerprint);
});

test('fingerprinting does not establish verified identity or authorization', () => {
  const result = identifyRemediationInputs(input());

  for (const field of [
    'identityVerified',
    'inputsPinned',
    'prAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized'
  ]) {
    assert.equal(result[field], false);
  }

  assert.equal(result.qualificationRequired, true);
});
