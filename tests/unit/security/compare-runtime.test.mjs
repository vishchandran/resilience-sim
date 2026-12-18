import test from 'node:test';
import assert from 'node:assert/strict';

import {
  compare,
  decide
} from '../../../scripts/engineering/security/compare-runtime.mjs';

function report(ids) {
  return {
    SchemaVersion: 2,
    ArtifactType: 'container_image',
    Results: [{
      Class: 'os-pkgs',
      Type: 'alpine',
      Vulnerabilities: ids.map(id => ({
        VulnerabilityID: id,
        PkgName: 'test-package',
        Severity: 'HIGH'
      }))
    }]
  };
}

function evaluate(before, after) {
  return decide([
    compare('test-image', report(before), report(after))
  ]);
}

test('No additional security benefit', () => {
  assert.equal(
    evaluate(['A'], ['A']),
    'MONITOR_NO_ADDITIONAL_BENEFIT'
  );
});

test('Partial remediation', () => {
  assert.equal(
    evaluate(['A', 'B'], ['B']),
    'PROPOSE_RUNTIME_REMEDIATION'
  );
});

test('Complete remediation', () => {
  assert.equal(
    evaluate(['A'], []),
    'PROPOSE_RUNTIME_REMEDIATION'
  );
});

test('New vulnerability introduced', () => {
  assert.equal(
    evaluate(['A'], ['A', 'B']),
    'HOLD_FOR_REVIEW'
  );
});

test('Improvement with new vulnerability', () => {
  assert.equal(
    evaluate(['A', 'B'], ['C']),
    'HOLD_FOR_REVIEW'
  );
});

test('Invalid scanner report rejected', () => {
  assert.throws(() => compare(
    'test-image', {}, report([])
  ));
});

test('Empty comparison rejected', () => {
  assert.throws(() => decide([]));
});

test('Duplicate findings counted correctly', () => {
  const result = compare(
    'test-image',
    report(['A', 'A']),
    report(['A'])
  );

  assert.equal(result.resolved, 1);
  assert.equal(result.introduced, 0);
});

test('Inconsistent counts rejected', () => {
  assert.throws(() => decide([{
    baseline: 2,
    candidate: 1,
    resolved: 0,
    introduced: 0
  }]));
});

test('Clean baseline and candidate', () => {
  assert.equal(
    evaluate([], []),
    'MONITOR_NO_ADDITIONAL_BENEFIT'
  );
});
