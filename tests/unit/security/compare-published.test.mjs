import test from 'node:test';
import assert from 'node:assert/strict';

import {
  compareLifecycle,
  decideLifecycle
} from '../../../scripts/engineering/security/compare-published.mjs';

function report(ids) {
  return {
    SchemaVersion: 2,
    ArtifactType: 'container_image',
    Results: [{
      Target: 'alpine',
      Class: 'os-pkgs',
      Type: 'alpine',
      Vulnerabilities: ids.map(id => ({
        VulnerabilityID: id,
        PkgName: 'test-package',
        Severity: 'HIGH',
        InstalledVersion: '1.0'
      }))
    }]
  };
}

function scenario(published, baseline, candidate) {
  return [
    'reference-service',
    'python-runtime',
    'validation-probe'
  ].map(image =>
    compareLifecycle(
      image,
      report(published),
      report(baseline),
      report(candidate)
    )
  );
}

test('Unchanged exposure continues monitoring', () => {
  const result = decideLifecycle(
    scenario(['A', 'B'], ['A', 'B'], ['A', 'B'])
  );

  assert.equal(
    result.decision,
    'MONITOR_NO_ADDITIONAL_BENEFIT'
  );
});

test('Existing configuration provides rebuild benefit', () => {
  const result = decideLifecycle(
    scenario(['A', 'B'], ['A'], ['A'])
  );

  assert.equal(result.decision, 'PROPOSE_REBUILD');
});

test('Candidate configuration provides additional benefit', () => {
  const result = decideLifecycle(
    scenario(['A', 'B'], ['A', 'B'], ['A'])
  );

  assert.equal(
    result.decision,
    'PROPOSE_RUNTIME_REMEDIATION'
  );
});

test('Rebuild and candidate both provide improvement', () => {
  const result = decideLifecycle(
    scenario(['A', 'B', 'C'], ['A', 'B'], ['A'])
  );

  assert.equal(
    result.decision,
    'PROPOSE_RUNTIME_REMEDIATION'
  );
});

test('New baseline vulnerability requires review', () => {
  const result = decideLifecycle(
    scenario(['A'], ['A', 'B'], ['A', 'B'])
  );

  assert.equal(result.decision, 'HOLD_FOR_REVIEW');
});

test('New candidate vulnerability requires review', () => {
  const result = decideLifecycle(
    scenario(['A'], ['A'], ['A', 'B'])
  );

  assert.equal(result.decision, 'HOLD_FOR_REVIEW');
});

test('Equal counts cannot conceal replacement vulnerabilities', () => {
  const result = decideLifecycle(
    scenario(['A'], ['A'], ['B'])
  );

  assert.equal(result.decision, 'HOLD_FOR_REVIEW');
});

test('Net improvement cannot conceal new vulnerabilities', () => {
  const result = decideLifecycle(
    scenario(['A', 'B', 'C'], ['A', 'B', 'C'], ['D'])
  );

  assert.equal(result.decision, 'HOLD_FOR_REVIEW');
});

test('Clean candidate does not authorize publication', () => {
  const result = decideLifecycle(
    scenario(['A'], ['A'], [])
  );

  assert.equal(result.publicationAuthorized, false);
});

test('Rebuild recommendation does not authorize execution', () => {
  const result = decideLifecycle(
    scenario(['A'], [], [])
  );

  assert.equal(result.rebuildAuthorized, false);
});

test('Remediation recommendation does not authorize PR', () => {
  const result = decideLifecycle(
    scenario(['A'], ['A'], [])
  );

  assert.equal(result.prAuthorized, false);
});

test('Improvement does not authorize issue closure', () => {
  const result = decideLifecycle(
    scenario(['A'], ['A'], [])
  );

  assert.equal(result.issueClosureAuthorized, false);
});

test('Incomplete image coverage rejected', () => {
  const results = scenario(['A'], ['A'], []);

  results.pop();

  assert.throws(() => decideLifecycle(results));
});

test('Duplicate image coverage rejected', () => {
  const results = scenario(['A'], ['A'], []);

  results[2] = results[0];

  assert.throws(() => decideLifecycle(results));
});

test('Inconsistent comparison rejected', () => {
  const results = scenario(['A'], ['A'], []);

  results[0].overall.candidate = 99;

  assert.throws(() => decideLifecycle(results));
});

test('Empty comparison rejected', () => {
  assert.throws(() => decideLifecycle([]));
});
