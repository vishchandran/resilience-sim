import assert from 'node:assert/strict';

const REQUIRED_VALIDATIONS = [
  'runtimeValidation',
  'publishedImageComparison',
  'functionalRegression',
  'databaseValidation',
  'configurationValidation',
  'executionCleanup'
];

export function assessRebuildQualification(input) {
  assert.equal(input.schema_version, 1);
  assert.equal(input.decision, 'PROPOSE_REBUILD');
  assert.ok(Array.isArray(input.comparisons));
  assert.ok(input.validations);

  const result = {
    schema_version: 1,
    decision: 'REBUILD_REVIEW_REQUIRED',
    qualificationPassed: false,
    resolvedFindings: 0,
    introducedFindings: 0,
    reasons: [],
    humanApprovalRequired: true,
    prAuthorized: false,
    rebuildAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    mergeAuthorized: false,
    issueClosureAuthorized: false
  };

  if (!input.comparisons.length) {
    result.reasons.push('MISSING_COMPARISON_EVIDENCE');
  }

  const components = new Set();

  for (const comparison of input.comparisons) {
    assert.equal(typeof comparison.component, 'string');
    assert.ok(!components.has(comparison.component));

    components.add(comparison.component);

    for (const field of [
      'baseline',
      'candidate',
      'resolved',
      'introduced'
    ]) {
      assert.ok(
        Number.isSafeInteger(comparison[field]) &&
        comparison[field] >= 0
      );
    }

    assert.equal(
      comparison.baseline -
      comparison.resolved +
      comparison.introduced,
      comparison.candidate
    );

    assert.ok(comparison.resolved <= comparison.baseline);

    result.resolvedFindings += comparison.resolved;
    result.introducedFindings += comparison.introduced;

    if (comparison.publicationGate !== 'PASS') {
      result.reasons.push(
        `SECURITY_GATE_NOT_PASSED:${comparison.component}`
      );
    }
  }

  if (result.resolvedFindings === 0) {
    result.reasons.push('NO_DEMONSTRATED_SECURITY_BENEFIT');
  }

  if (result.introducedFindings > 0) {
    result.reasons.push('NEW_VULNERABILITIES_INTRODUCED');
  }

  for (const validation of REQUIRED_VALIDATIONS) {
    if (input.validations[validation] !== 'PASS') {
      result.reasons.push(`VALIDATION_REQUIRED:${validation}`);
    }
  }

  if (input.fullFunctionalRegressionRequired !== false) {
    result.reasons.push('FULL_FUNCTIONAL_REGRESSION_REQUIRED');
  }

  if (!result.reasons.length) {
    result.decision = 'REBUILD_QUALIFIED_PENDING_PATCH_VERIFICATION';
    result.qualificationPassed = true;
  }

  return result;
}
