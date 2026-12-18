import assert from 'node:assert/strict';

import {
  compare
} from './compare-runtime.mjs';

export function compareLifecycle(
  image,
  published,
  baseline,
  candidate
) {
  const rebuild = compare(
    image, published, baseline
  );

  const remediation = compare(
    image, baseline, candidate
  );

  const overall = compare(
    image, published, candidate
  );

  return {
    image,
    rebuild,
    remediation,
    overall
  };
}

export function decideLifecycle(results) {
  assert.ok(Array.isArray(results));
  assert.ok(results.length > 0);

  const expected = [
    'reference-service',
    'python-runtime',
    'validation-probe'
  ];

  assert.equal(results.length, expected.length);

  assert.deepEqual(
    results.map(item => item.image).sort(),
    expected.sort()
  );

  for (const item of results) {
    for (const comparison of [
      item.rebuild,
      item.remediation,
      item.overall
    ]) {
      assert.equal(comparison.image, item.image);

      assert.ok([
        comparison.baseline,
        comparison.candidate,
        comparison.resolved,
        comparison.introduced
      ].every(value =>
        Number.isInteger(value) && value >= 0
      ));

      assert.ok(
        comparison.resolved <= comparison.baseline
      );

      assert.ok(
        comparison.introduced <= comparison.candidate
      );

      assert.equal(
        comparison.baseline -
        comparison.resolved +
        comparison.introduced,
        comparison.candidate
      );

      assert.equal(
        comparison.publicationGate,
        comparison.candidate === 0
          ? 'PASS' : 'BLOCKED'
      );
    }

    assert.equal(
      item.rebuild.baseline,
      item.overall.baseline
    );

    assert.equal(
      item.rebuild.candidate,
      item.remediation.baseline
    );

    assert.equal(
      item.remediation.candidate,
      item.overall.candidate
    );
  }

  let decision = 'MONITOR_NO_ADDITIONAL_BENEFIT';

  if (results.some(item =>
    item.rebuild.introduced > 0 ||
    item.remediation.introduced > 0 ||
    item.overall.introduced > 0
  )) {
    decision = 'HOLD_FOR_REVIEW';

  } else if (results.some(item =>
    item.remediation.resolved > 0
  )) {
    decision = 'PROPOSE_RUNTIME_REMEDIATION';

  } else if (results.some(item =>
    item.rebuild.resolved > 0
  )) {
    decision = 'PROPOSE_REBUILD';
  }

  return {
    schema_version: 1,
    decision,
    results,
    functionalRegressionRequired: true,
    humanApprovalRequired: true,
    rebuildAuthorized: false,
    prAuthorized: false,
    publicationAuthorized: false,
    issueClosureAuthorized: false
  };
}
