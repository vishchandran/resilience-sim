import test from 'node:test';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';

import {
  bindAcceptedQualification
} from '../../../scripts/engineering/security/read-accepted-qualification.mjs';

const lockBytes = Buffer.from('accepted-build-lock');

function candidate() {
  return {
    id: 'prometheus',
    build_inputs: {
      status: 'locked',
      lock_file:
        'infra/build/self-managed/prometheus/build-lock.json'
    },
    engineering_qualification: {
      status: 'accepted',
      platform: 'linux/arm64',
      qualified_digest: 'sha256:' + 'a'.repeat(64),
      build_lock_sha256: crypto.createHash('sha256')
        .update(lockBytes).digest('hex'),
      accepted_revision: 'b'.repeat(40),
      qualification_revision: 'c'.repeat(40),
      engineering_ci_run: '123',
      hosted_signing_run: '456',
      owner_acceptance_date: '2026-12-30',
      release_authorized: false,
      authenticated_build_provenance: false,
      outstanding_release_controls: [
        'controlled_registry_release_qualification'
      ]
    }
  };
}

function evaluate(overrides = {}) {
  return bindAcceptedQualification({
    candidate: candidate(),
    historicalCandidate: candidate(),
    lockBytes,
    ...overrides
  });
}

test('accepted qualification and matching lock retained', () => {
  const result = evaluate();

  assert.equal(result.historicalQualification, 'ACCEPTED');
  assert.equal(result.buildLockMatches, true);
});

test('changed lock is detected without erasing history', () => {
  const result = evaluate({
    lockBytes: Buffer.from('changed')
  });

  assert.equal(result.buildLockMatches, false);
  assert.equal(result.historicalQualification, 'ACCEPTED');
});

test('modified acceptance identity rejected', () => {
  const modified = candidate();

  modified.engineering_qualification.qualified_digest =
    'sha256:' + 'd'.repeat(64);

  assert.throws(() => evaluate({ candidate: modified }));
});

test('modified acceptance status rejected', () => {
  const modified = candidate();

  modified.engineering_qualification.status = 'pending';

  assert.throws(() => evaluate({ candidate: modified }));
});

test('cross-component evidence rejected', () => {
  const modified = candidate();
  modified.id = 'loki';

  assert.throws(() => evaluate({ candidate: modified }));
});

test('unexpected lock path rejected', () => {
  const modified = candidate();
  modified.build_inputs.lock_file = '../build-lock.json';

  assert.throws(() => evaluate({ candidate: modified }));
});

test('historical identity does not establish current scan', () => {
  const result = evaluate();

  assert.equal(result.currentScanVerified, false);
  assert.equal(result.materialInputsVerified, false);
  assert.equal(result.identityType, 'UNVERIFIED');
});

test('historical qualification never authorizes release', () => {
  const result = evaluate();

  for (const field of [
    'executionAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'authenticatedBuildProvenance'
  ]) {
    assert.equal(result[field], false);
  }
});
