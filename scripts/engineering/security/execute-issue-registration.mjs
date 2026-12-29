import assert from 'node:assert/strict';

import {
  planRegistration
} from './plan-issue-registration.mjs';

import {
  createOrRecoverIssue
} from './create-security-issue.mjs';

import {
  reconcileRegistration
} from './reconcile-registration.mjs';

const REPO = 'vishchandran/resilience-sim';

export async function executeIssueRegistration({
  authorization,
  findings,
  register,
  catalogue,
  associations,
  adapter
}) {
  assert.equal(authorization.schema_version, 1);
  assert.equal(authorization.repository, REPO);

  assert.equal(
    authorization.mode,
    'CONTROLLED_EXECUTION'
  );

  assert.equal(authorization.mergeAuthorized, false);
  assert.equal(authorization.publicationAuthorized, false);
  assert.equal(authorization.deploymentAuthorized, false);
  assert.equal(authorization.issueClosureAuthorized, false);

  assert.ok(Array.isArray(findings));
  assert.ok(Array.isArray(register));

  const operations = authorization.operations.filter(
    item =>
      item.type === 'REVIEW_NEW_ISSUE' &&
      item.authorized === true
  );

  const identities = new Set();

  for (const operation of operations) {
    assert.equal(
      operation.disposition,
      'EXECUTE_NEW_ISSUE'
    );

    assert.match(
      operation.fingerprint,
      /^[a-f0-9]{64}$/
    );

    assert.ok(
      !identities.has(operation.fingerprint),
      'Duplicate authorized issue operation'
    );

    identities.add(operation.fingerprint);
  }

  const selected = operations.map(operation => {
    const matches = findings.filter(
      finding =>
        finding.fingerprint === operation.fingerprint &&
        finding.action === 'PROPOSE_NEW_ISSUE'
    );

    assert.equal(
      matches.length,
      1,
      'Authorized finding missing or ambiguous'
    );

    return matches[0];
  });

  if (selected.length > 0) {
    assert.equal(authorization.writeAuthorized, true);
  }

  // Assess all unmatched findings for owner review.
  // Only explicitly authorized findings may proceed to writes.
  const assessment = planRegistration({
    findings,
    register,
    catalogue,
    associations
  });

  const plan = planRegistration({
    findings: selected,
    register,
    catalogue,
    associations
  });

  await adapter.verifyContext();

  // Detect duplicate or ambiguous registrations before writes.
  const initial = reconcileRegistration({
    issues: await adapter.listIssues(),
    register
  });

  assert.equal(
    initial.review.length,
    0,
    'Unresolved registration ambiguity requires review'
  );

  const results = [];

  for (const registration of plan.registrations) {
    const finding = selected.find(
      item =>
        item.fingerprint === registration.fingerprint
    );

    assert.ok(finding);

    await adapter.verifyContext();

    const result = await createOrRecoverIssue({
      registration,
      finding,
      authorization,
      adapter
    });

    results.push(result);

    // Persist each completed operation before continuing.
    await adapter.recordResult(result);
  }

  const recovery = reconcileRegistration({
    issues: await adapter.listIssues(),
    register
  });

  return {
    schema_version: 1,
    repository: REPO,
    authorizedOperations: operations.length,
    ownerReviewRequired: assessment.ownerReviewRequired,
    deferredAuthorizedOperations: plan.ownerReviewRequired.length,
    results,
    pendingRegistrations: recovery.pending,
    completedRegistrations: recovery.completed,
    registrationReview: recovery.review,
    governanceApprovalRequired: true,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };
}
