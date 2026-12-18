import assert from 'node:assert/strict';

const REPOSITORY = 'vishchandran/resilience-sim';

export function authorizeExecution({
  manifest,
  completion,
  eligibility,
  evidence,
  context
}) {
  for (const document of [
    manifest, completion, eligibility, evidence
  ]) {
    assert.equal(document.schema_version, 1);
  }

  assert.equal(manifest.repository, REPOSITORY);
  assert.equal(manifest.executionMode, 'LIVE_DRY_RUN');
  assert.equal(manifest.writeAuthorized, false);
  assert.equal(manifest.humanApprovalRequired, true);

  for (const document of [
    manifest, completion, eligibility
  ]) {
    assert.equal(document.publicationAuthorized, false);
    assert.equal(document.issueClosureAuthorized, false);
  }

  assert.equal(completion.execution, 'PASS');
  assert.equal(completion.executionCleanup, 'PASS');
  assert.equal(completion.writeAuthorized, false);
  assert.equal(completion.decision, eligibility.decision);

  for (const key of [
    'runtimeValidation',
    'functionalRegression',
    'databaseValidation',
    'publishedImageComparison',
    'configurationValidation',
    'executionCleanup'
  ]) {
    assert.equal(evidence[key], 'PASS', key);
  }

  assert.equal(
    evidence.fullFunctionalRegressionRequired,
    false
  );

  assert.notEqual(
    eligibility.decision,
    'VALIDATION_FAILED'
  );

  assert.equal(context.repository, REPOSITORY);
  assert.equal(context.sourceRef, 'refs/heads/main');
  assert.equal(context.sourceVerified, true);

  assert.match(context.sourceCommit, /^[a-f0-9]{40}$/);
  assert.equal(
    context.sourceCommit,
    context.currentMainCommit,
    'Main changed after assessment'
  );

  assert.ok([
    'DRY_RUN',
    'CONTROLLED_EXECUTION'
  ].includes(context.mode));

  assert.ok(Array.isArray(manifest.operations));

  const operations = [];
  const identities = new Set();

  for (const operation of manifest.operations) {
    assert.equal(operation.authorized, false);

    let identity;
    let disposition = 'REVIEW_REQUIRED';

    switch (operation.type) {
      case 'UPDATE_EXISTING_ISSUE':
        assert.ok(Number.isInteger(operation.issue));
        assert.ok(operation.issue > 0);

        assert.match(
          operation.originalBodyHash,
          /^[a-f0-9]{64}$/
        );

        assert.match(
          operation.proposedBodyHash,
          /^[a-f0-9]{64}$/
        );

        assert.notEqual(
          operation.originalBodyHash,
          operation.proposedBodyHash
        );

        identity = `issue:${operation.issue}`;

        if (context.issueWritesEnabled === true) {
          disposition = 'EXECUTE_EXISTING_UPDATE';
        }
        break;

      case 'REVIEW_NEW_ISSUE':
        assert.match(
          operation.fingerprint,
          /^[a-f0-9]{64}$/
        );

        identity = `finding:${operation.fingerprint}`;

        if (context.issueWritesEnabled === true &&
            context.registrationEnabled === true) {
          disposition = 'EXECUTE_NEW_ISSUE';
        }
        break;

      case 'REVIEW_REMEDIATION_PR':
        identity = 'remediation-pr';

        assert.equal(
          eligibility.decision,
          'ELIGIBLE_FOR_REMEDIATION_PR'
        );

        assert.equal(eligibility.prAuthorized, true);
        assert.equal(
          eligibility.humanApprovalRequired,
          true
        );

        assert.equal(completion.prEligible, true);

        assert.equal(
          evidence.decision,
          'PROPOSE_RUNTIME_REMEDIATION'
        );

        if (context.prWritesEnabled === true &&
            context.patchVerified === true) {
          disposition = 'EXECUTE_REMEDIATION_PR';
        }
        break;

      case 'REVIEW_EXISTING_ASSOCIATION':
        assert.match(
          operation.fingerprint,
          /^[a-f0-9]{64}$/
        );

        identity = `finding:${operation.fingerprint}`;
        break;

      case 'REVIEW_REBUILD':
      case 'HOLD_FOR_ENGINEERING_REVIEW':
        identity = operation.type;
        break;

      default:
        throw new Error(
          `Unsupported operation: ${operation.type}`
        );
    }

    assert.ok(
      !identities.has(identity),
      `Duplicate operation: ${identity}`
    );

    identities.add(identity);

    const authorized =
      context.mode === 'CONTROLLED_EXECUTION' &&
      disposition.startsWith('EXECUTE_');

    operations.push({
      ...operation,
      disposition,
      authorized
    });
  }

  return {
    schema_version: 1,
    repository: REPOSITORY,
    sourceCommit: context.sourceCommit,
    mode: context.mode,
    operations,
    writeAuthorized: operations.some(
      item => item.authorized
    ),
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false,
    humanApprovalRequired: true
  };
}
