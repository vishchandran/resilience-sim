import test from 'node:test';
import assert from 'node:assert/strict';

import {
  reconcileRebuildQualification
} from '../../../scripts/engineering/security/reconcile-rebuild-qualification.mjs';

function fixture() {
  return [
    {
      schema_version: 1,
      decision: 'PROPOSE_REBUILD',
      results: [{
        component: 'python-runtime',
        overall: {
          baseline: 2,
          candidate: 0,
          resolved: 2,
          introduced: 0,
          publicationGate: 'PASS'
        }
      }]
    },
    {
      schema_version: 1,
      decision: 'PROPOSE_REBUILD',
      runtimeValidation: 'PASS',
      publishedImageComparison: 'PASS',
      functionalRegression: 'PASS',
      databaseValidation: 'PASS',
      configurationValidation: 'PASS',
      executionCleanup: 'PASS',
      fullFunctionalRegressionRequired: false
    },
    {
      schema_version: 1,
      decision: 'REBUILD_REVIEW_REQUIRED',
      prAuthorized: false
    }
  ];
}

test('Completed validation qualifies rebuild', () => {
  const result = reconcileRebuildQualification(...fixture());

  assert.equal(
    result.eligibility.decision,
    'REBUILD_QUALIFIED_PENDING_PATCH_VERIFICATION'
  );

  assert.equal(result.eligibility.prAuthorized, false);
});

test('Pending cleanup prevents qualification', () => {
  const input = fixture();
  input[1].executionCleanup = 'PENDING';

  const result = reconcileRebuildQualification(...input);

  assert.equal(
    result.eligibility.decision,
    'REBUILD_REVIEW_REQUIRED'
  );
});

test('Pending database validation prevents qualification', () => {
  const input = fixture();
  input[1].databaseValidation = 'PENDING';

  const result = reconcileRebuildQualification(...input);

  assert.equal(
    result.evidence.rebuildQualification.qualificationPassed,
    false
  );
});

test('Unrelated remediation decision remains unchanged', () => {
  const input = fixture();
  input[0].decision = 'PROPOSE_RUNTIME_REMEDIATION';

  const result = reconcileRebuildQualification(...input);

  assert.equal(result.changed, false);
  assert.deepEqual(result.eligibility, input[2]);
});

test('Reconciliation is deterministic', () => {
  const input = fixture();

  const first = reconcileRebuildQualification(...input);

  const second = reconcileRebuildQualification(
    input[0],
    first.evidence,
    first.eligibility
  );

  assert.deepEqual(first, second);
});

test('Inconsistent lifecycle evidence rejected', () => {
  const input = fixture();
  input[1].decision = 'MONITOR';

  assert.throws(() =>
    reconcileRebuildQualification(...input)
  );
});

test('Reconciliation cannot authorize release', () => {
  const result = reconcileRebuildQualification(...fixture());

  for (const field of [
    'prAuthorized',
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(result.eligibility[field], false);
  }
});
