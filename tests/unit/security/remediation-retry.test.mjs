import test from 'node:test';
import assert from 'node:assert/strict';

import {
  evaluateRemediationRetry
} from '../../../scripts/engineering/security/evaluate-qualification-reuse.mjs';

const fingerprint = 'sha256:' + 'a'.repeat(64);

function attempt(status, failureClass, id = 'run-1') {
  return {
    fingerprint,
    attemptId: id,
    status,
    failureClass
  };
}

function evaluate(attempts = [], historyVerified = true) {
  return evaluateRemediationRetry({
    schema_version: 1,
    fingerprint,
    historyVerified,
    attempts
  });
}

test('verified empty history permits first attempt', () => {
  assert.equal(evaluate().firstAttemptEligible, true);
});

test('unverified history blocks execution planning', () => {
  assert.equal(
    evaluate([], false).decision,
    'HOLD_UNVERIFIED_HISTORY'
  );
});

test('existing qualification requires reuse assessment', () => {
  assert.equal(
    evaluate([attempt('QUALIFIED')]).decision,
    'REVIEW_QUALIFICATION_REUSE'
  );
});

test('open PR prevents duplicate attempt', () => {
  assert.equal(
    evaluate([attempt('PR_OPEN')]).decision,
    'HOLD_EXISTING_PR'
  );
});

test('in-progress execution prevents concurrent attempt', () => {
  assert.equal(
    evaluate([attempt('IN_PROGRESS')]).decision,
    'HOLD_IN_PROGRESS'
  );
});

test('one transient failure permits bounded retry', () => {
  assert.equal(
    evaluate([
      attempt('FAILED', 'TRANSIENT_INFRASTRUCTURE')
    ]).retryEligible,
    true
  );
});

test('second transient failure exhausts retry limit', () => {
  assert.equal(
    evaluate([
      attempt('FAILED', 'TRANSIENT_INFRASTRUCTURE'),
      attempt('FAILED', 'TRANSIENT_INFRASTRUCTURE', 'run-2')
    ]).decision,
    'HOLD_RETRY_LIMIT'
  );
});

for (const failureClass of [
  'SECURITY',
  'FUNCTIONAL',
  'CAPACITY',
  'RECOVERY',
  'POLICY',
  'UNKNOWN'
]) {
  test(`${failureClass} failure requires review`, () => {
    assert.equal(
      evaluate([
        attempt('FAILED', failureClass)
      ]).decision,
      'HOLD_ENGINEERING_FAILURE'
    );
  });
}

test('blocked attempt requires review', () => {
  assert.equal(
    evaluate([attempt('BLOCKED')]).decision,
    'HOLD_ENGINEERING_FAILURE'
  );
});

test('different material fingerprint permits first attempt', () => {
  assert.equal(
    evaluate([{
      ...attempt('FAILED', 'SECURITY'),
      fingerprint: 'sha256:' + 'b'.repeat(64)
    }]).firstAttemptEligible,
    true
  );
});

test('duplicate attempt identities rejected', () => {
  assert.throws(() => evaluate([
    attempt('FAILED', 'TRANSIENT_INFRASTRUCTURE'),
    attempt('FAILED', 'TRANSIENT_INFRASTRUCTURE')
  ]));
});

test('unknown status rejected', () => {
  assert.throws(() => evaluate([
    attempt('INVALID')
  ]));
});

test('retry eligibility never authorizes execution or release', () => {
  const result = evaluate([
    attempt('FAILED', 'TRANSIENT_INFRASTRUCTURE')
  ]);

  for (const field of [
    'executionAuthorized',
    'prAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized'
  ]) {
    assert.equal(result[field], false);
  }
});

import {
  evaluateRemediationExecution
} from '../../../scripts/engineering/security/evaluate-qualification-reuse.mjs';

import { test as executionTest } from 'node:test';
import executionAssert from 'node:assert/strict';

const executionFingerprint = 'sha256:' + 'a'.repeat(64);

function executionInput(overrides = {}) {
  return {
    schema_version: 1,
    platform: 'linux/arm64',
    component: 'python-runtime',
    scanVerified: true,
    scanIdentityMatches: true,
    materialInputsVerified: true,
    materialInputsChanged: true,
    eligiblePatchAvailable: true,
    candidateInputsVerified: true,
    attemptHistoryVerified: true,
    actionableFindings: 2,
    previousAttempts: [],
    candidateFingerprint: executionFingerprint,
    ...overrides
  };
}

function executionAttempt(status, extra = {}) {
  return {
    fingerprint: executionFingerprint,
    attemptId: 'attempt-1',
    status,
    ...extra
  };
}

const executionCases = [
  ['first attempt', {}, 'PLAN_AFFECTED_REBUILD', true],

  ['unverified history', {
    attemptHistoryVerified: false
  }, 'HOLD_FOR_REVIEW', false],

  ['unverified scan', {
    scanVerified: false
  }, 'HOLD_FOR_REVIEW', false],

  ['no eligible patch', {
    eligiblePatchAvailable: false
  }, 'MONITOR_NO_ELIGIBLE_PATCH', false],

  ['unchanged inputs', {
    materialInputsChanged: false
  }, 'HOLD_FOR_REVIEW', false],

  ['existing PR', {
    previousAttempts: [executionAttempt('PR_OPEN')]
  }, 'HOLD_EXISTING_PR', false],

  ['existing qualification', {
    previousAttempts: [executionAttempt('QUALIFIED')]
  }, 'REVIEW_QUALIFICATION_REUSE', false],

  ['active attempt', {
    previousAttempts: [executionAttempt('IN_PROGRESS')]
  }, 'HOLD_IN_PROGRESS', false],

  ['transient retry', {
    previousAttempts: [
      executionAttempt('FAILED', {
        failureClass: 'TRANSIENT_INFRASTRUCTURE'
      })
    ]
  }, 'PLAN_AFFECTED_REBUILD', true],

  ['security failure', {
    previousAttempts: [
      executionAttempt('FAILED', {
        failureClass: 'SECURITY'
      })
    ]
  }, 'HOLD_ENGINEERING_FAILURE', false],

  ['retry limit', {
    previousAttempts: [
      executionAttempt('FAILED', {
        failureClass: 'TRANSIENT_INFRASTRUCTURE'
      }),
      executionAttempt('FAILED', {
        attemptId: 'attempt-2',
        failureClass: 'TRANSIENT_INFRASTRUCTURE'
      })
    ]
  }, 'HOLD_RETRY_LIMIT', false],

  ['no actionable findings', {
    actionableFindings: 0,
    materialInputsChanged: false
  }, 'MONITOR', false]
];

for (const [name, overrides, decision, rebuild] of executionCases) {
  executionTest(`Integrated execution: ${name}`, () => {
    const result = evaluateRemediationExecution(
      executionInput(overrides)
    );

    executionAssert.equal(result.decision, decision);
    executionAssert.equal(result.rebuildRequired, rebuild);
    executionAssert.equal(result.attemptRequired, rebuild);

    for (const field of [
      'executionAuthorized',
      'prAuthorized',
      'mergeAuthorized',
      'publicationAuthorized',
      'deploymentAuthorized',
      'issueClosureAuthorized'
    ]) {
      executionAssert.equal(result[field], false);
    }
  });
}
