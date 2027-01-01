import assert from 'node:assert/strict';

const REPOSITORY = 'vishchandran/resilience-sim';
const WORKFLOW_ID = 459631248;

const STATUSES = new Set([
  'IN_PROGRESS',
  'QUALIFIED',
  'PR_OPEN',
  'FAILED',
  'BLOCKED'
]);

const FAILURE_CLASSES = new Set([
  'TRANSIENT_INFRASTRUCTURE',
  'SECURITY',
  'FUNCTIONAL',
  'CAPACITY',
  'RECOVERY',
  'POLICY',
  'UNKNOWN'
]);

const TRANSITIONS = {
  IN_PROGRESS: new Set(['QUALIFIED', 'FAILED', 'BLOCKED']),
  QUALIFIED: new Set(['PR_OPEN', 'BLOCKED']),
  PR_OPEN: new Set(),
  FAILED: new Set(),
  BLOCKED: new Set()
};

export function validateAttemptRecord(record) {
  assert.ok(record && typeof record === 'object');
  assert.equal(record.schema_version, 1);
  assert.equal(record.repository, REPOSITORY);
  assert.equal(record.workflowId, WORKFLOW_ID);
  assert.equal(record.platform, 'linux/arm64');

  assert.match(
    record.component,
    /^[a-z0-9][a-z0-9-]{0,79}$/
  );

  assert.match(record.fingerprint, /^sha256:[a-f0-9]{64}$/);
  assert.match(record.sourceCommit, /^[a-f0-9]{40}$/);

  for (const field of ['runId', 'runAttempt']) {
    assert.ok(
      Number.isSafeInteger(record[field]) &&
      record[field] > 0,
      `Invalid ${field}`
    );
  }

  assert.equal(
    record.attemptId,
    `${record.runId}-${record.runAttempt}-${record.component}`
  );

  assert.ok(STATUSES.has(record.status));

  if (record.status === 'FAILED') {
    assert.ok(FAILURE_CLASSES.has(record.failureClass));
  } else {
    assert.equal(record.failureClass, null);
  }

  if (
    ['QUALIFIED', 'PR_OPEN'].includes(record.status) ||
    (
      record.status === 'BLOCKED' &&
      record.qualifiedIdentity !== null
    )
  ) {
    assert.match(
      record.qualifiedIdentity,
      /^sha256:[a-f0-9]{64}$/
    );

    assert.ok([
      'manifest-digest',
      'local-image-id'
    ].includes(record.identityType));
  } else {
    assert.equal(record.qualifiedIdentity, null);
    assert.equal(record.identityType, null);
  }

  if (record.status === 'PR_OPEN') {
    assert.ok(
      Number.isSafeInteger(record.pullRequestNumber) &&
      record.pullRequestNumber > 0
    );
  } else {
    assert.equal(record.pullRequestNumber, null);
  }

  for (const field of [
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(record[field], false);
  }

  return true;
}

export function validateAttemptTransition(previous, next) {
  validateAttemptRecord(previous);
  validateAttemptRecord(next);

  for (const field of [
    'schema_version',
    'repository',
    'workflowId',
    'platform',
    'component',
    'fingerprint',
    'sourceCommit',
    'runId',
    'runAttempt',
    'attemptId'
  ]) {
    assert.equal(
      next[field],
      previous[field],
      `Immutable attempt field changed: ${field}`
    );
  }

  assert.ok(
    TRANSITIONS[previous.status].has(next.status),
    `Invalid transition: ${previous.status} -> ${next.status}`
  );

  if (
    previous.qualifiedIdentity === null &&
    next.status === 'BLOCKED'
  ) {
    assert.equal(next.qualifiedIdentity, null);
    assert.equal(next.identityType, null);
  }

  if (previous.qualifiedIdentity !== null) {
    assert.equal(
      next.qualifiedIdentity,
      previous.qualifiedIdentity
    );

    assert.equal(next.identityType, previous.identityType);
  }

  return true;
}

// Metadata validation is not authentication. The expected
// actor ID must come from a separately verified installation
// identity, never from the issue body.
export function validateAttemptAuthor(issue, expectedActorId) {
  assert.ok(Number.isSafeInteger(expectedActorId));
  assert.ok(expectedActorId > 0);
  assert.equal(issue?.user?.id, expectedActorId);
  assert.equal(issue?.user?.type, 'Bot');

  return {
    authorMetadataMatches: true,
    historyVerified: false,
    executionAuthorized: false
  };
}
