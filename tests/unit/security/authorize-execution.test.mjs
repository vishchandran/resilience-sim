import test from 'node:test';
import assert from 'node:assert/strict';

import {
  authorizeExecution
} from '../../../scripts/engineering/security/authorize-execution.mjs';

const REPO = 'vishchandran/resilience-sim';
const SHA = 'a'.repeat(40);
const HASH = 'b'.repeat(64);

function fixture() {
  return {
    manifest: {
      schema_version: 1,
      repository: REPO,
      executionMode: 'LIVE_DRY_RUN',
      writeAuthorized: false,
      publicationAuthorized: false,
      issueClosureAuthorized: false,
      humanApprovalRequired: true,
      operations: [{
        type: 'UPDATE_EXISTING_ISSUE',
        issue: 28,
        originalBodyHash: HASH,
        proposedBodyHash: 'c'.repeat(64),
        authorized: false
      }]
    },
    completion: {
      schema_version: 1,
      execution: 'PASS',
      executionCleanup: 'PASS',
      decision: 'MONITOR',
      prEligible: false,
      writeAuthorized: false,
      publicationAuthorized: false,
      issueClosureAuthorized: false
    },
    eligibility: {
      schema_version: 1,
      decision: 'MONITOR',
      prAuthorized: false,
      humanApprovalRequired: true,
      publicationAuthorized: false,
      issueClosureAuthorized: false
    },
    evidence: {
      schema_version: 1,
      decision: 'MONITOR_NO_ADDITIONAL_BENEFIT',
      runtimeValidation: 'PASS',
      functionalRegression: 'PASS',
      databaseValidation: 'PASS',
      publishedImageComparison: 'PASS',
      configurationValidation: 'PASS',
      executionCleanup: 'PASS',
      fullFunctionalRegressionRequired: false
    },
    context: {
      repository: REPO,
      sourceRef: 'refs/heads/main',
      sourceCommit: SHA,
      currentMainCommit: SHA,
      sourceVerified: true,
      mode: 'CONTROLLED_EXECUTION',
      issueWritesEnabled: true,
      registrationEnabled: false,
      prWritesEnabled: false,
      patchVerified: false
    }
  };
}

function newIssue(input) {
  input.manifest.operations = [{
    type: 'REVIEW_NEW_ISSUE',
    fingerprint: HASH,
    authorized: false
  }];
}

function remediationPR(input) {
  input.manifest.operations = [{
    type: 'REVIEW_REMEDIATION_PR',
    authorized: false
  }];

  input.eligibility.decision =
    'ELIGIBLE_FOR_REMEDIATION_PR';

  input.eligibility.prAuthorized = true;

  input.completion.decision =
    input.eligibility.decision;

  input.completion.prEligible = true;

  input.evidence.decision =
    'PROPOSE_RUNTIME_REMEDIATION';
}

test('Existing issue update authorized', () => {
  const result = authorizeExecution(fixture());
  assert.equal(result.writeAuthorized, true);
  assert.equal(result.operations[0].authorized, true);
});

test('Dry run never authorizes writes', () => {
  const input = fixture();
  input.context.mode = 'DRY_RUN';
  assert.equal(
    authorizeExecution(input).writeAuthorized,
    false
  );
});

test('Disabled issue writes remain disabled', () => {
  const input = fixture();
  input.context.issueWritesEnabled = false;
  assert.equal(
    authorizeExecution(input).writeAuthorized,
    false
  );
});

test('New issue requires registration capability', () => {
  const input = fixture();
  newIssue(input);
  assert.equal(
    authorizeExecution(input).writeAuthorized,
    false
  );
});

test('New issue with registration enabled', () => {
  const input = fixture();
  newIssue(input);
  input.context.registrationEnabled = true;
  assert.equal(
    authorizeExecution(input).operations[0].authorized,
    true
  );
});

test('PR requires write capability and verified patch', () => {
  const input = fixture();
  remediationPR(input);
  input.context.prWritesEnabled = true;
  assert.equal(
    authorizeExecution(input).writeAuthorized,
    false
  );
});

test('Verified eligible PR may be created', () => {
  const input = fixture();
  remediationPR(input);
  input.context.prWritesEnabled = true;
  input.context.patchVerified = true;
  const result = authorizeExecution(input);
  assert.equal(result.writeAuthorized, true);
  assert.equal(result.mergeAuthorized, false);
});

test('Ineligible PR rejected', () => {
  const input = fixture();
  remediationPR(input);
  input.eligibility.prAuthorized = false;
  assert.throws(() => authorizeExecution(input));
});

test('Changed main commit rejected', () => {
  const input = fixture();
  input.context.currentMainCommit = 'd'.repeat(40);
  assert.throws(() => authorizeExecution(input));
});

test('Feature branch execution rejected', () => {
  const input = fixture();
  input.context.sourceRef = 'refs/heads/feature';
  assert.throws(() => authorizeExecution(input));
});

test('Unverified source rejected', () => {
  const input = fixture();
  input.context.sourceVerified = false;
  assert.throws(() => authorizeExecution(input));
});

test('Historical evidence rejected', () => {
  const input = fixture();
  input.manifest.executionMode = 'HISTORICAL_READ_ONLY';
  assert.throws(() => authorizeExecution(input));
});

test('Duplicate operations rejected', () => {
  const input = fixture();
  input.manifest.operations.push(
    input.manifest.operations[0]
  );
  assert.throws(() => authorizeExecution(input));
});

test('Preauthorized operation rejected', () => {
  const input = fixture();
  input.manifest.operations[0].authorized = true;
  assert.throws(() => authorizeExecution(input));
});

test('Unknown operation rejected', () => {
  const input = fixture();
  input.manifest.operations[0].type = 'MERGE_PR';
  assert.throws(() => authorizeExecution(input));
});

test('Empty manifest requires no writes', () => {
  const input = fixture();
  input.manifest.operations = [];
  assert.equal(
    authorizeExecution(input).writeAuthorized,
    false
  );
});

test('Review operation never authorizes writes', () => {
  const input = fixture();
  input.manifest.operations = [{
    type: 'REVIEW_REBUILD',
    authorized: false
  }];
  assert.equal(
    authorizeExecution(input).writeAuthorized,
    false
  );
});

test('Publication, deployment and closure prohibited', () => {
  const result = authorizeExecution(fixture());
  assert.equal(result.publicationAuthorized, false);
  assert.equal(result.deploymentAuthorized, false);
  assert.equal(result.issueClosureAuthorized, false);
  assert.equal(result.mergeAuthorized, false);
  assert.equal(result.humanApprovalRequired, true);
});

for (const key of [
  'runtimeValidation',
  'functionalRegression',
  'databaseValidation',
  'publishedImageComparison',
  'configurationValidation',
  'executionCleanup'
]) {
  test(`Failed ${key} blocks execution`, () => {
    const input = fixture();
    input.evidence[key] = 'FAIL';
    assert.throws(() => authorizeExecution(input));
  });
}
