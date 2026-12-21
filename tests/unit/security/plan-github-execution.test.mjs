import test from 'node:test';
import assert from 'node:assert/strict';

import {
  planExecution
} from '../../../scripts/engineering/security/plan-github-execution.mjs';

function input() {
  return {
    executionMode: 'LIVE_DRY_RUN',
    association: {
      schema_version: 1,
      writeAuthorized: false,
      closureAuthorized: false,
      unmatched: [],
      actions: [{
        issue: 28,
        action: 'PROPOSE_EXISTING_ISSUE_UPDATE'
      }]
    },
    updates: {
      schema_version: 1,
      repository: 'vishchandran/resilience-sim',
      writeAuthorized: false,
      publicationAuthorized: false,
      issueClosureAuthorized: false,
      updates: [{
        issue: 28,
        operation: 'UPDATE_BODY',
        originalBody: 'Original',
        proposedBody: 'Updated',
        writeAuthorized: false
      }]
    },
    eligibility: {
      schema_version: 1,
      decision: 'MONITOR',
      prAuthorized: false,
      publicationAuthorized: false,
      issueClosureAuthorized: false,
      humanApprovalRequired: true
    },
    lifecycle: {
      schema_version: 1,
      decision: 'MONITOR_NO_ADDITIONAL_BENEFIT',
      publicationAuthorized: false,
      issueClosureAuthorized: false
    }
  };
}

test('Existing issue update planned', () => {
  const result = planExecution(input());

  assert.equal(result.operations.length, 1);
  assert.equal(
    result.operations[0].type,
    'UPDATE_EXISTING_ISSUE'
  );
});

test('Original and proposed content hashes retained', () => {
  const result = planExecution(input());

  assert.match(
    result.operations[0].originalBodyHash,
    /^[a-f0-9]{64}$/
  );

  assert.match(
    result.operations[0].proposedBodyHash,
    /^[a-f0-9]{64}$/
  );
});

test('Duplicate issue operations rejected', () => {
  const data = input();

  data.updates.updates.push(
    data.updates.updates[0]
  );

  assert.throws(() => planExecution(data));
});

test('Unassociated issue update rejected', () => {
  const data = input();
  data.association.actions = [];

  assert.throws(() => planExecution(data));
});

test('New vulnerability requires issue review', () => {
  const data = input();

  data.association.unmatched.push({
    fingerprint: 'a'.repeat(64),
    id: 'CVE-TEST-001',
    package: 'new-package',
    action: 'PROPOSE_NEW_ISSUE',
    writeAuthorized: false
  });

  assert.ok(planExecution(data).operations.some(
    item => item.type === 'REVIEW_NEW_ISSUE'
  ));
});

test('Eligible remediation requires PR review', () => {
  const data = input();

  data.eligibility.decision =
    'ELIGIBLE_FOR_REMEDIATION_PR';

  data.eligibility.prAuthorized = true;

  data.lifecycle.decision =
    'PROPOSE_RUNTIME_REMEDIATION';

  assert.ok(planExecution(data).operations.some(
    item => item.type === 'REVIEW_REMEDIATION_PR'
  ));
});

test('Inconsistent PR eligibility rejected', () => {
  const data = input();

  data.eligibility.decision =
    'ELIGIBLE_FOR_REMEDIATION_PR';

  data.eligibility.prAuthorized = true;

  assert.throws(() => planExecution(data));
});

test('Rebuild remains separate from remediation PR', () => {
  const data = input();
  data.lifecycle.decision = 'PROPOSE_REBUILD';

  const result = planExecution(data);

  assert.ok(result.operations.some(
    item => item.type === 'REVIEW_REBUILD'
  ));

  assert.ok(!result.operations.some(
    item => item.type === 'REVIEW_REMEDIATION_PR'
  ));
});

test('Failed validation requires engineering review', () => {
  const data = input();
  data.eligibility.decision = 'VALIDATION_FAILED';

  assert.ok(planExecution(data).operations.some(
    item => item.type === 'HOLD_FOR_ENGINEERING_REVIEW'
  ));
});

test('Historical evidence cannot authorize writes', () => {
  const data = input();

  data.executionMode = 'HISTORICAL_READ_ONLY';

  const result = planExecution(data);

  assert.equal(result.writeAuthorized, false);

  assert.ok(result.operations.every(
    item => item.authorized === false
  ));
});

test('Unsupported execution mode rejected', () => {
  const data = input();
  data.executionMode = 'UNRESTRICTED';

  assert.throws(() => planExecution(data));
});

test('Publication and closure remain prohibited', () => {
  const result = planExecution(input());

  assert.equal(result.publicationAuthorized, false);
  assert.equal(result.issueClosureAuthorized, false);
});

test('Wrong repository rejected', () => {
  const data = input();
  data.updates.repository = 'other/repository';

  assert.throws(() => planExecution(data));
});

test('Closed issue recurrence is review-only', () => {
  const data = input();

  data.updates.updates = [];

  data.association.actions = [{
    issue: 29,
    action: 'REVIEW_CLOSED_ISSUE',
    writeAuthorized: false,
    closureAuthorized: false,
    findings: [{
      fingerprint: 'b'.repeat(64),
      id: 'CVE-TEST-002',
      package: 'sqlite-libs'
    }]
  }];

  const result = planExecution(data);

  assert.equal(result.operations.length, 1);

  const operation = result.operations[0];

  assert.equal(operation.type, 'REVIEW_EXISTING_ASSOCIATION');
  assert.equal(operation.reason, 'CLOSED_ISSUE_RECURRENCE');
  assert.equal(operation.issue, 29);
  assert.equal(operation.authorized, false);
  assert.equal(result.writeAuthorized, false);
  assert.equal(result.issueClosureAuthorized, false);
  assert.equal(result.publicationAuthorized, false);
});

test('Closed issue recurrence cannot authorize a body update', () => {
  const data = input();

  data.association.actions[0].action = 'REVIEW_CLOSED_ISSUE';

  assert.throws(() => planExecution(data));
});
