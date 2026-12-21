import test from 'node:test';
import assert from 'node:assert/strict';

import {
  evaluate
} from '../../../scripts/engineering/security/remediation-eligibility.mjs';

function evidence() {
  return {
    schema_version: 1,
    decision: 'PROPOSE_RUNTIME_REMEDIATION',
    results: [
      {
        image: 'reference-service',
        baseline: 13,
        candidate: 12,
        resolved: 1,
        introduced: 0,
        publicationGate: 'BLOCKED'
      },
      {
        image: 'python-runtime',
        baseline: 13,
        candidate: 13,
        resolved: 0,
        introduced: 0,
        publicationGate: 'BLOCKED'
      },
      {
        image: 'validation-probe',
        baseline: 16,
        candidate: 16,
        resolved: 0,
        introduced: 0,
        publicationGate: 'BLOCKED'
      },
      {
        image: 'postgresql',
        baseline: 0,
        candidate: 0,
        resolved: 0,
        introduced: 0,
        publicationGate: 'PASS'
      }
    ],
    runtimeValidation: 'PASS',
    functionalRegression: 'PASS',
    databaseValidation: 'PASS',
    publishedImageComparison: 'PASS',
    configurationValidation: 'PASS',
    executionCleanup: 'PASS',
    fullFunctionalRegressionRequired: false
  };
}

test('Validated improvement is PR eligible', () => {
  const result = evaluate(evidence());

  assert.equal(result.prAuthorized, true);
  assert.equal(
    result.decision,
    'ELIGIBLE_FOR_REMEDIATION_PR'
  );
});

test('PR eligibility does not authorize publication', () => {
  assert.equal(
    evaluate(evidence()).publicationAuthorized, false
  );
});

test('PR eligibility does not authorize issue closure', () => {
  assert.equal(
    evaluate(evidence()).issueClosureAuthorized, false
  );
});

test('Human approval remains mandatory', () => {
  assert.equal(
    evaluate(evidence()).humanApprovalRequired, true
  );
});

test('No additional benefit continues monitoring', () => {
  const input = evidence();
  input.decision = 'MONITOR_NO_ADDITIONAL_BENEFIT';

  const result = evaluate(input);

  assert.equal(result.decision, 'MONITOR');
  assert.equal(result.prAuthorized, false);
});

test('Failed execution blocks PR', () => {
  const input = evidence();
  input.decision = 'VALIDATION_FAILED';

  assert.equal(evaluate(input).prAuthorized, false);
});

test('New vulnerability blocks PR', () => {
  const input = evidence();

  input.results[0].introduced = 1;
  input.results[0].candidate = 13;

  assert.equal(
    evaluate(input).decision, 'HOLD_FOR_REVIEW'
  );
});

test('Incomplete image coverage blocks PR', () => {
  const input = evidence();
  input.results.pop();

  assert.equal(evaluate(input).prAuthorized, false);
});

test('Invalid vulnerability counts block PR', () => {
  const input = evidence();
  input.results[0].candidate = 99;

  assert.equal(evaluate(input).prAuthorized, false);
});

test('Invalid publication gate blocks PR', () => {
  const input = evidence();
  input.results[0].publicationGate = 'PASS';

  assert.equal(evaluate(input).prAuthorized, false);
});

for (const key of [
  'runtimeValidation',
  'functionalRegression',
  'databaseValidation',
  'publishedImageComparison',
  'configurationValidation',
  'executionCleanup'
]) {
  test(`Missing ${key} blocks PR`, () => {
    const input = evidence();
    delete input[key];

    assert.equal(evaluate(input).prAuthorized, false);
  });
}

test('Outstanding functional regression blocks PR', () => {
  const input = evidence();
  input.fullFunctionalRegressionRequired = true;

  assert.equal(evaluate(input).prAuthorized, false);
});

test('Invalid evidence schema blocks PR', () => {
  assert.equal(evaluate({}).prAuthorized, false);
});

test('Unsupported decision blocks PR', () => {
  const input = evidence();
  input.decision = 'UNKNOWN';

  assert.equal(evaluate(input).prAuthorized, false);
});


test('PostgreSQL-only improvement is PR eligible', () => {
  const input = evidence();

  input.results[0].candidate = input.results[0].baseline;
  input.results[0].resolved = 0;

  Object.assign(input.results[3], {
    baseline: 1,
    candidate: 0,
    resolved: 1,
    introduced: 0,
    publicationGate: 'PASS'
  });

  assert.equal(evaluate(input).prAuthorized, true);
});

test('New PostgreSQL vulnerability blocks remediation', () => {
  const input = evidence();

  Object.assign(input.results[3], {
    baseline: 0,
    candidate: 1,
    resolved: 0,
    introduced: 1,
    publicationGate: 'BLOCKED'
  });

  assert.equal(
    evaluate(input).decision,
    'HOLD_FOR_REVIEW'
  );
});

test('Missing PostgreSQL assessment blocks remediation', () => {
  const input = evidence();

  input.results = input.results.filter(
    item => item.image !== 'postgresql'
  );

  assert.equal(evaluate(input).prAuthorized, false);
});

test('Duplicate managed image cannot replace PostgreSQL', () => {
  const input = evidence();

  input.results[3] = { ...input.results[0] };

  assert.equal(evaluate(input).prAuthorized, false);
});

test('Inconsistent PostgreSQL security gate blocks PR', () => {
  const input = evidence();

  input.results[3].publicationGate = 'BLOCKED';

  assert.equal(evaluate(input).prAuthorized, false);
});
