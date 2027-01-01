import test from 'node:test';
import assert from 'node:assert/strict';

import {
  assessRebuildQualification
} from '../../../scripts/engineering/security/assess-rebuild-qualification.mjs';

function fixture() {
  return {
    schema_version: 1,
    decision: 'PROPOSE_REBUILD',
    comparisons: [{
      component: 'example-runtime',
      baseline: 2,
      candidate: 0,
      resolved: 2,
      introduced: 0,
      publicationGate: 'PASS'
    }],
    validations: {
      runtimeValidation: 'PASS',
      publishedImageComparison: 'PASS',
      functionalRegression: 'PASS',
      databaseValidation: 'PASS',
      configurationValidation: 'PASS',
      executionCleanup: 'PASS'
    },
    fullFunctionalRegressionRequired: false
  };
}

test('Qualified rebuild requires patch verification', () => {
  const result = assessRebuildQualification(fixture());

  assert.equal(result.qualificationPassed, true);
  assert.equal(
    result.decision,
    'REBUILD_QUALIFIED_PENDING_PATCH_VERIFICATION'
  );
  assert.equal(result.prAuthorized, false);
});

test('Missing regression prevents qualification', () => {
  const input = fixture();
  input.validations.functionalRegression = 'PENDING';

  assert.equal(
    assessRebuildQualification(input).qualificationPassed,
    false
  );
});

test('Introduced vulnerabilities prevent qualification', () => {
  const input = fixture();
  input.comparisons[0].introduced = 1;
  input.comparisons[0].candidate = 1;

  assert.equal(
    assessRebuildQualification(input).qualificationPassed,
    false
  );
});

test('Failed security gate prevents qualification', () => {
  const input = fixture();
  input.comparisons[0].publicationGate = 'BLOCKED';

  assert.equal(
    assessRebuildQualification(input).qualificationPassed,
    false
  );
});

test('No security improvement prevents qualification', () => {
  const input = fixture();
  input.comparisons[0].baseline = 0;
  input.comparisons[0].resolved = 0;

  assert.equal(
    assessRebuildQualification(input).qualificationPassed,
    false
  );
});

test('Invalid comparison arithmetic rejected', () => {
  const input = fixture();
  input.comparisons[0].candidate = 9;

  assert.throws(() => assessRebuildQualification(input));
});

test('Missing comparison evidence prevents qualification', () => {
  const input = fixture();
  input.comparisons = [];

  assert.equal(
    assessRebuildQualification(input).qualificationPassed,
    false
  );
});

test('Duplicate component evidence rejected', () => {
  const input = fixture();
  input.comparisons.push({ ...input.comparisons[0] });

  assert.throws(() => assessRebuildQualification(input));
});

test('Outstanding full regression prevents qualification', () => {
  const input = fixture();
  input.fullFunctionalRegressionRequired = true;

  assert.equal(
    assessRebuildQualification(input).qualificationPassed,
    false
  );
});

test('Qualification cannot authorize release or merge', () => {
  const result = assessRebuildQualification(fixture());

  for (const field of [
    'prAuthorized',
    'rebuildAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'mergeAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(result[field], false);
  }
});
