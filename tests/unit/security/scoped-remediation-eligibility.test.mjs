import test from 'node:test';
import assert from 'node:assert/strict';

import {
  evaluateScopedEligibility as evaluate
} from '../../../scripts/engineering/security/remediation-eligibility.mjs';

function evidence() {
  const identity = `sha256:${'a'.repeat(64)}`;

  return {
    schema_version: 1,
    platform: 'linux/arm64',
    affectedComponents: [
      'python-runtime',
      'reference-service'
    ],
    coverage: [
      ...['python-runtime', 'reference-service'].map(component => ({
        component,
        identity,
        disposition: 'AFFECTED_QUALIFIED',
        scanVerified: true,
        findings: 0,
        candidateIdentityVerified: true,
        functionalRegression: 'PASS'
      })),
      {
        component: 'validation-probe',
        identity,
        disposition: 'RETAINED_UNCHANGED',
        scanVerified: true,
        findings: 0,
        unchangedIdentityVerified: true,
        buildDefinitionUnchanged: true
      },
      {
        component: 'postgresql',
        identity,
        disposition: 'REGRESSION_DEPENDENCY',
        scanVerified: true,
        findings: 0,
        dependencyIdentityVerified: true,
        functionalRegression: 'PASS'
      }
    ],
    securityQualification: 'PASS',
    targetedVulnerabilityVerification: 'PASS',
    candidateBoundFunctionalRegression: 'PASS',
    applicationRegression: 'PASS',
    integrationRegression: 'PASS',
    cleanupVerification: 'PASS',
    currentScanVerified: true,
    fullUpgradeInputsPinned: true,
    repositorySnapshotVerified: true,
    durableAvailabilityVerified: true,
    materialBuildDefinitionVerified: true,
    sourcePatchVerified: true,
    attemptHistoryVerified: true,
    duplicatePRCheckPassed: true
  };
}

test('Complete scoped evidence reaches PR review only', () => {
  const result = evaluate(evidence());

  assert.equal(result.coverageValidated, true);
  assert.equal(result.engineeringQualificationPassed, true);
  assert.equal(
    result.decision,
    'SCOPED_QUALIFICATION_READY_FOR_PR_REVIEW'
  );

  for (const key of [
    'prAuthorized',
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(result[key], false);
  }

  assert.equal(result.humanApprovalRequired, true);
});

test('Missing managed image blocks qualification', () => {
  const input = evidence();
  input.coverage.pop();

  assert.equal(evaluate(input).coverageValidated, false);
});

test('Duplicate image cannot replace required coverage', () => {
  const input = evidence();
  input.coverage[3] = { ...input.coverage[0] };

  assert.equal(evaluate(input).coverageValidated, false);
});

test('Retained scan without unchanged identity blocks review', () => {
  const input = evidence();
  input.coverage[2].unchangedIdentityVerified = false;

  assert.equal(evaluate(input).coverageValidated, false);
});

test('Retained image with changed build definition blocks review', () => {
  const input = evidence();
  input.coverage[2].buildDefinitionUnchanged = false;

  assert.equal(evaluate(input).coverageValidated, false);
});

test('PostgreSQL dependency cannot be presented as published image', () => {
  const input = evidence();
  input.coverage[3].disposition = 'RETAINED_UNCHANGED';

  assert.equal(evaluate(input).coverageValidated, false);
});

test('Unverified candidate identity blocks review', () => {
  const input = evidence();
  input.coverage[0].candidateIdentityVerified = false;

  assert.equal(evaluate(input).coverageValidated, false);
});

test('Unverified PostgreSQL identity blocks review', () => {
  const input = evidence();
  input.coverage[3].dependencyIdentityVerified = false;

  assert.equal(evaluate(input).coverageValidated, false);
});

test('Remaining findings block qualification', () => {
  const input = evidence();
  input.coverage[0].findings = 1;

  assert.equal(evaluate(input).coverageValidated, false);
});

test('Invalid image identity blocks qualification', () => {
  const input = evidence();
  input.coverage[0].identity = 'mutable-tag';

  assert.equal(evaluate(input).coverageValidated, false);
});

test('Duplicate affected scope blocks qualification', () => {
  const input = evidence();
  input.affectedComponents.push('python-runtime');

  assert.equal(evaluate(input).coverageValidated, false);
});

test('Unknown affected component blocks qualification', () => {
  const input = evidence();
  input.affectedComponents.push('unknown');

  assert.equal(evaluate(input).coverageValidated, false);
});

for (const key of [
  'securityQualification',
  'targetedVulnerabilityVerification',
  'candidateBoundFunctionalRegression',
  'applicationRegression',
  'integrationRegression',
  'cleanupVerification'
]) {
  test(`Missing ${key} blocks engineering qualification`, () => {
    const input = evidence();
    delete input[key];

    assert.equal(
      evaluate(input).engineeringQualificationPassed,
      false
    );
  });
}

for (const key of [
  'currentScanVerified',
  'fullUpgradeInputsPinned',
  'repositorySnapshotVerified',
  'durableAvailabilityVerified',
  'materialBuildDefinitionVerified',
  'sourcePatchVerified',
  'attemptHistoryVerified',
  'duplicatePRCheckPassed'
]) {
  test(`Unverified ${key} blocks PR review`, () => {
    const input = evidence();
    input[key] = false;

    const result = evaluate(input);

    assert.equal(result.engineeringQualificationPassed, true);
    assert.equal(result.decision, 'HOLD_FOR_REVIEW');
    assert.equal(result.prAuthorized, false);
  });
}

test('Invalid schema fails closed', () => {
  assert.equal(evaluate(null).prAuthorized, false);
});

test('Invalid platform fails closed', () => {
  const input = evidence();
  input.platform = 'linux/amd64';

  assert.equal(evaluate(input).coverageValidated, false);
});
