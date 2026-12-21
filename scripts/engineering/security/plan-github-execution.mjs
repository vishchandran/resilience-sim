import assert from 'node:assert/strict';
import crypto from 'node:crypto';

export function planExecution({
  association,
  updates,
  eligibility,
  lifecycle,
  executionMode
}) {
  for (const document of [
    association,
    updates,
    eligibility,
    lifecycle
  ]) {
    assert.equal(document.schema_version, 1);
  }

  assert.equal(
    updates.repository,
    'vishchandran/resilience-sim'
  );

  assert.equal(association.writeAuthorized, false);
  assert.equal(association.closureAuthorized, false);
  assert.equal(updates.writeAuthorized, false);
  assert.equal(updates.publicationAuthorized, false);
  assert.equal(updates.issueClosureAuthorized, false);
  assert.equal(eligibility.publicationAuthorized, false);
  assert.equal(eligibility.issueClosureAuthorized, false);
  assert.equal(lifecycle.publicationAuthorized, false);
  assert.equal(lifecycle.issueClosureAuthorized, false);

  assert.ok([
    'HISTORICAL_READ_ONLY',
    'LIVE_DRY_RUN'
  ].includes(executionMode));

  assert.ok(Array.isArray(updates.updates));
  assert.ok(Array.isArray(association.unmatched));
  assert.ok(Array.isArray(association.actions));

  const operations = [];
  const usedIssues = new Set();

  for (const update of updates.updates) {
    assert.equal(update.operation, 'UPDATE_BODY');
    assert.equal(update.writeAuthorized, false);
    assert.ok(Number.isInteger(update.issue));
    assert.ok(update.issue > 0);
    assert.ok(!usedIssues.has(update.issue));

    usedIssues.add(update.issue);

    const matches = association.actions.filter(
      item => item.issue === update.issue &&
        item.action === 'PROPOSE_EXISTING_ISSUE_UPDATE'
    );

    assert.equal(matches.length, 1);

    assert.equal(typeof update.originalBody, 'string');
    assert.equal(typeof update.proposedBody, 'string');

    assert.notEqual(
      update.originalBody,
      update.proposedBody
    );

    operations.push({
      type: 'UPDATE_EXISTING_ISSUE',
      issue: update.issue,
      originalBodyHash: crypto.createHash('sha256')
        .update(update.originalBody)
        .digest('hex'),
      proposedBodyHash: crypto.createHash('sha256')
        .update(update.proposedBody)
        .digest('hex'),
      authorized: false
    });
  }

  for (const action of association.actions) {
    if (action.action !== 'REVIEW_CLOSED_ISSUE') {
      continue;
    }

    assert.equal(action.writeAuthorized, false);
    assert.equal(action.closureAuthorized, false);
    assert.ok(Number.isInteger(action.issue));
    assert.ok(action.issue > 0);
    assert.ok(Array.isArray(action.findings));
    assert.ok(action.findings.length > 0);

    for (const finding of action.findings) {
      assert.match(finding.fingerprint, /^[a-f0-9]{64}$/);

      operations.push({
        type: 'REVIEW_EXISTING_ASSOCIATION',
        reason: 'CLOSED_ISSUE_RECURRENCE',
        issue: action.issue,
        fingerprint: finding.fingerprint,
        vulnerability: finding.id,
        package: finding.package,
        authorized: false
      });
    }
  }

  for (const finding of association.unmatched) {
    assert.match(
      finding.fingerprint,
      /^[a-f0-9]{64}$/
    );

    assert.equal(finding.writeAuthorized, false);

    const type = finding.action === 'PROPOSE_NEW_ISSUE'
      ? 'REVIEW_NEW_ISSUE'
      : 'REVIEW_EXISTING_ASSOCIATION';

    operations.push({
      type,
      fingerprint: finding.fingerprint,
      vulnerability: finding.id,
      package: finding.package,
      authorized: false
    });
  }

  if (
    eligibility.decision ===
      'ELIGIBLE_FOR_REMEDIATION_PR'
  ) {
    assert.equal(
      lifecycle.decision,
      'PROPOSE_RUNTIME_REMEDIATION'
    );

    assert.equal(eligibility.prAuthorized, true);
    assert.equal(eligibility.humanApprovalRequired, true);

    operations.push({
      type: 'REVIEW_REMEDIATION_PR',
      authorized: false
    });

  } else if (
    lifecycle.decision === 'PROPOSE_REBUILD'
  ) {
    operations.push({
      type: 'REVIEW_REBUILD',
      authorized: false
    });

  } else if (
    eligibility.decision === 'VALIDATION_FAILED' ||
    lifecycle.decision === 'HOLD_FOR_REVIEW'
  ) {
    operations.push({
      type: 'HOLD_FOR_ENGINEERING_REVIEW',
      authorized: false
    });
  }

  return {
    schema_version: 1,
    repository: updates.repository,
    executionMode,
    operations,
    writeAuthorized: false,
    publicationAuthorized: false,
    issueClosureAuthorized: false,
    humanApprovalRequired: true
  };
}
