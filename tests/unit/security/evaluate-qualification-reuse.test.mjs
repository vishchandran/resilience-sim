import test from 'node:test';
import assert from 'node:assert/strict';

import {
  evaluateQualificationReuse
} from '../../../scripts/engineering/security/evaluate-qualification-reuse.mjs';

const sha = value => 'sha256:' + value.repeat(64);

function input(overrides = {}) {
  return {
    schema_version: 1,
    platform: 'linux/arm64',
    component: 'prometheus',
    scanVerified: true,
    scanIdentityMatches: true,
    materialInputsVerified: true,
    materialInputsChanged: false,
    actionableFindings: 0,
    eligiblePatchAvailable: false,
    candidateInputsVerified: false,
    candidateFingerprint: null,
    attemptHistoryVerified: true,
    previousAttempts: [],
    acceptedQualification: {
      component: 'prometheus',
      platform: 'linux/arm64',
      status: 'accepted',
      identity: sha('a'),
      identityType: 'manifest-digest'
    },
    ...overrides
  };
}

function remediation(overrides = {}) {
  return input({
    actionableFindings: 2,
    eligiblePatchAvailable: true,
    candidateInputsVerified: true,
    candidateFingerprint: sha('b'),
    materialInputsChanged: true,
    ...overrides
  });
}

test('accepted unchanged qualification retained', () => {
  const result = evaluateQualificationReuse(input());

  assert.equal(result.decision, 'RETAIN_QUALIFICATION');
  assert.equal(result.rebuildRequired, false);
});

test('clean image without qualification is monitored', () => {
  assert.equal(evaluateQualificationReuse(input({
    acceptedQualification: null
  })).decision, 'MONITOR');
});

test('unrelated repository revision does not trigger rebuild', () => {
  const first = input({ sourceCommit: 'a'.repeat(40) });
  const second = input({ sourceCommit: 'b'.repeat(40) });

  assert.deepEqual(
    evaluateQualificationReuse(first),
    evaluateQualificationReuse(second)
  );
});

test('scan database refresh alone does not trigger rebuild', () => {
  const first = input({ scanDatabase: sha('c') });
  const second = input({ scanDatabase: sha('d') });

  assert.deepEqual(
    evaluateQualificationReuse(first),
    evaluateQualificationReuse(second)
  );
});

test('new vulnerability without patch is monitored', () => {
  assert.equal(evaluateQualificationReuse(input({
    actionableFindings: 2
  })).decision, 'MONITOR_NO_ELIGIBLE_PATCH');
});

test('verified new remediation requires affected rebuild', () => {
  const result = evaluateQualificationReuse(remediation());

  assert.equal(result.decision, 'PLAN_AFFECTED_REBUILD');
  assert.equal(result.rebuildRequired, true);
  assert.equal(result.freshQualificationRequired, true);
});

for (const status of [
  'QUALIFIED',
  'PR_OPEN',
  'IN_PROGRESS',
  'FAILED',
  'BLOCKED'
]) {
  test(`identical ${status} attempt does not rebuild`, () => {
    const result = evaluateQualificationReuse(remediation({
      previousAttempts: [{
        fingerprint: sha('b'),
        status
      }]
    }));

    assert.equal(result.decision, 'HOLD_EXISTING_ATTEMPT');
    assert.equal(result.rebuildRequired, false);
  });
}

test('different historical attempt does not prevent remediation', () => {
  assert.equal(evaluateQualificationReuse(remediation({
    previousAttempts: [{
      fingerprint: sha('c'),
      status: 'QUALIFIED'
    }]
  })).decision, 'PLAN_AFFECTED_REBUILD');
});

for (const field of [
  'scanVerified',
  'scanIdentityMatches',
  'materialInputsVerified',
  'candidateInputsVerified',
  'attemptHistoryVerified'
]) {
  test(`unverified ${field} prevents rebuild`, () => {
    const result = evaluateQualificationReuse(remediation({
      [field]: false
    }));

    assert.equal(result.decision, 'HOLD_FOR_REVIEW');
    assert.equal(result.rebuildRequired, false);
  });
}

test('unchanged candidate inputs do not rebuild', () => {
  assert.equal(evaluateQualificationReuse(remediation({
    materialInputsChanged: false
  })).decision, 'HOLD_FOR_REVIEW');
});

test('clean scan with changed inputs requires assessment', () => {
  assert.equal(evaluateQualificationReuse(input({
    materialInputsChanged: true
  })).decision, 'HOLD_FOR_REVIEW');
});

test('Grafana local image identity is supported', () => {
  assert.equal(evaluateQualificationReuse(input({
    component: 'grafana',
    acceptedQualification: {
      component: 'grafana',
      platform: 'linux/arm64',
      status: 'accepted',
      identity: sha('e'),
      identityType: 'local-image-id'
    }
  })).decision, 'RETAIN_QUALIFICATION');
});

test('qualification from another component rejected', () => {
  assert.throws(() => evaluateQualificationReuse(input({
    component: 'loki'
  })));
});

test('rebuild planning never grants release authorization', () => {
  const result = evaluateQualificationReuse(remediation());

  for (const field of [
    'executionAuthorized',
    'prAuthorized',
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(result[field], false);
  }
});
