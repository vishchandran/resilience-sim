import test from 'node:test';
import assert from 'node:assert/strict';

import {
  fingerprint,
  reconcile
} from '../../../scripts/engineering/security/reconcile-issues.mjs';

function finding(overrides = {}) {
  return {
    id: 'CVE-TEST-001',
    package: 'test-package',
    ecosystem: 'alpine',
    image: 'reference-service',
    installed: '1.0',
    fixed: '1.1',
    severity: 'HIGH',
    ...overrides
  };
}

function issue(overrides = {}) {
  const entry = reconcile([finding()], []).actions[0];

  return {
    number: 100,
    title: 'Security vulnerability',
    state: 'OPEN',
    body: `${entry.marker}\n${entry.exposureMarker}`,
    ...overrides
  };
}

test('New vulnerability proposes issue', () => {
  const result = reconcile([finding()], []);

  assert.equal(
    result.actions[0].action,
    'PROPOSE_NEW_ISSUE'
  );
});

test('Same vulnerability across images is grouped', () => {
  const result = reconcile([
    finding(),
    finding({ image: 'python-runtime' })
  ], []);

  assert.equal(result.uniqueVulnerabilities, 1);
  assert.equal(result.actions[0].exposure.length, 2);
});

test('Repeated findings do not duplicate exposure', () => {
  const result = reconcile([
    finding(), finding()
  ], []);

  assert.equal(result.actions[0].exposure.length, 1);
});

test('Unchanged issue requires no update', () => {
  const result = reconcile([finding()], [issue()]);

  assert.equal(result.actions[0].action, 'NO_CHANGE');
});

test('Changed exposure proposes existing issue update', () => {
  const result = reconcile([
    finding({ fixed: '1.2' })
  ], [issue()]);

  assert.equal(
    result.actions[0].action,
    'UPDATE_EXISTING'
  );

  assert.equal(result.actions[0].issueNumber, 100);
});

test('Duplicate issues require review', () => {
  const result = reconcile(
    [finding()],
    [issue(), issue({ number: 101 })]
  );

  assert.equal(
    result.actions[0].action,
    'HOLD_DUPLICATE'
  );
});

test('Closed issue requires review', () => {
  const result = reconcile(
    [finding()],
    [issue({ state: 'CLOSED' })]
  );

  assert.equal(
    result.actions[0].action,
    'REVIEW_CLOSED_ISSUE'
  );
});

test('Legacy CVE issue is not duplicated automatically', () => {
  const result = reconcile([finding()], [{
    number: 101,
    state: 'OPEN',
    title: 'Existing vulnerability CVE-TEST-001',
    body: ''
  }]);

  assert.equal(
    result.actions[0].action,
    'REVIEW_LEGACY_MATCH'
  );
});

test('Different packages retain separate identities', () => {
  assert.notEqual(
    fingerprint(finding()),
    fingerprint(finding({ package: 'other-package' }))
  );
});

test('Different ecosystems retain separate identities', () => {
  assert.notEqual(
    fingerprint(finding()),
    fingerprint(finding({ ecosystem: 'python' }))
  );
});

test('Missing vulnerability identity is rejected', () => {
  assert.throws(() =>
    reconcile([finding({ id: '' })], [])
  );
});

test('No findings do not authorize issue closure', () => {
  const result = reconcile([], [issue()]);

  assert.equal(result.actions.length, 0);
  assert.equal(result.closureAuthorized, false);
});

test('Issue reconciliation never authorizes writes', () => {
  const result = reconcile([finding()], []);

  assert.equal(result.writeAuthorized, false);
  assert.equal(result.actions[0].writeAuthorized, false);
  assert.equal(result.actions[0].closureAuthorized, false);
});
