import test from 'node:test';
import assert from 'node:assert/strict';

import {
  validateAttemptRecord,
  validateAttemptTransition,
  validateAttemptAuthor
} from '../../../scripts/engineering/security/remediation-attempt-record.mjs';

function record(overrides = {}) {
  return {
    schema_version: 1,
    repository: 'vishchandran/resilience-sim',
    workflowId: 459631248,
    platform: 'linux/arm64',
    component: 'python-runtime',
    fingerprint: 'sha256:' + 'a'.repeat(64),
    sourceCommit: 'b'.repeat(40),
    runId: 100,
    runAttempt: 1,
    attemptId: '100-1-python-runtime',
    status: 'IN_PROGRESS',
    failureClass: null,
    qualifiedIdentity: null,
    identityType: null,
    pullRequestNumber: null,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false,
    ...overrides
  };
}

function qualified(overrides = {}) {
  return record({
    status: 'QUALIFIED',
    qualifiedIdentity: 'sha256:' + 'c'.repeat(64),
    identityType: 'manifest-digest',
    ...overrides
  });
}

test('Valid initial attempt', () => {
  assert.equal(validateAttemptRecord(record()), true);
});

for (const [name, overrides] of [
  ['wrong repository', {repository: 'other/repo'}],
  ['wrong workflow', {workflowId: 1}],
  ['wrong platform', {platform: 'linux/amd64'}],
  ['invalid fingerprint', {fingerprint: 'invalid'}],
  ['invalid revision', {sourceCommit: 'main'}],
  ['invalid run', {runId: 0}],
  ['invalid attempt ID', {attemptId: 'forged'}],
  ['invalid status', {status: 'UNKNOWN'}],
  ['unclassified failure', {status: 'FAILED'}],
  ['missing qualified identity', {status: 'QUALIFIED'}],
  ['publication authorization', {publicationAuthorized: true}],
  ['deployment authorization', {deploymentAuthorized: true}],
  ['merge authorization', {mergeAuthorized: true}],
  ['issue closure authorization', {issueClosureAuthorized: true}]
]) {
  test(`Reject ${name}`, () => {
    assert.throws(() => validateAttemptRecord(record(overrides)));
  });
}

test('Accept qualification transition', () => {
  assert.equal(
    validateAttemptTransition(record(), qualified()),
    true
  );
});

test('Accept classified failure', () => {
  assert.equal(
    validateAttemptTransition(
      record(),
      record({
        status: 'FAILED',
        failureClass: 'TRANSIENT_INFRASTRUCTURE'
      })
    ),
    true
  );
});

test('Accept blocked attempt', () => {
  assert.equal(
    validateAttemptTransition(
      record(),
      record({status: 'BLOCKED'})
    ),
    true
  );
});

test('Accept qualified attempt to PR transition', () => {
  assert.equal(
    validateAttemptTransition(
      qualified(),
      qualified({
        status: 'PR_OPEN',
        pullRequestNumber: 123
      })
    ),
    true
  );
});

test('Reject direct transition to PR', () => {
  assert.throws(() => validateAttemptTransition(
    record(),
    qualified({
      status: 'PR_OPEN',
      pullRequestNumber: 123
    })
  ));
});

test('Reject restart of failed attempt', () => {
  assert.throws(() => validateAttemptTransition(
    record({
      status: 'FAILED',
      failureClass: 'TRANSIENT_INFRASTRUCTURE'
    }),
    record()
  ));
});

test('Reject fingerprint mutation', () => {
  assert.throws(() => validateAttemptTransition(
    record(),
    qualified({
      fingerprint: 'sha256:' + 'd'.repeat(64)
    })
  ));
});

test('Reject qualified identity mutation', () => {
  assert.throws(() => validateAttemptTransition(
    qualified(),
    qualified({
      status: 'PR_OPEN',
      pullRequestNumber: 123,
      qualifiedIdentity: 'sha256:' + 'd'.repeat(64)
    })
  ));
});

test('Matching bot metadata cannot authorize execution', () => {
  const result = validateAttemptAuthor(
    {user: {id: 12345, type: 'Bot'}},
    12345
  );

  assert.equal(result.authorMetadataMatches, true);
  assert.equal(result.historyVerified, false);
  assert.equal(result.executionAuthorized, false);
});

test('Reject unexpected bot identity', () => {
  assert.throws(() => validateAttemptAuthor(
    {user: {id: 999, type: 'Bot'}},
    12345
  ));
});

test('Reject human-authored attempt', () => {
  assert.throws(() => validateAttemptAuthor(
    {user: {id: 12345, type: 'User'}},
    12345
  ));
});

test('Retain qualified identity when policy blocks progress', () => {
  assert.equal(
    validateAttemptTransition(
      qualified(),
      qualified({status: 'BLOCKED'})
    ),
    true
  );
});

test('Reject loss of historical qualified identity', () => {
  assert.throws(() => validateAttemptTransition(
    qualified(),
    record({status: 'BLOCKED'})
  ));
});

test('Reject changed historical identity on blocked transition', () => {
  assert.throws(() => validateAttemptTransition(
    qualified(),
    qualified({
      status: 'BLOCKED',
      qualifiedIdentity: 'sha256:' + 'e'.repeat(64)
    })
  ));
});

test('Reject fabricated qualification during initial block', () => {
  assert.throws(() => validateAttemptTransition(
    record(),
    qualified({status: 'BLOCKED'})
  ));
});

test('Reject incomplete historical identity on blocked record', () => {
  assert.throws(() => validateAttemptRecord(
    qualified({
      status: 'BLOCKED',
      identityType: null
    })
  ));
});
