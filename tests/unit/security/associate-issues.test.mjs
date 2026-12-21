import test from 'node:test';
import assert from 'node:assert/strict';

import {
  associate
} from '../../../scripts/engineering/security/associate-issues.mjs';

import {
  reconcile
} from '../../../scripts/engineering/security/reconcile-issues.mjs';

function config() {
  return {
    schema_version: 1,
    repository: 'vishchandran/resilience-sim',
    associations: [{
      id: 'alpine-busybox',
      ecosystem: 'alpine',
      packages: ['busybox', 'ssl_client'],
      issue: 28,
      engineering_issue: 'ISS-001',
      owner: 'Platform Engineering'
    }]
  };
}

function issues() {
  return [{
    number: 28,
    state: 'OPEN',
    body: ''
  }];
}

function findings() {
  return reconcile([
    {
      id: 'CVE-TEST-001',
      package: 'busybox',
      ecosystem: 'alpine',
      image: 'reference-service'
    },
    {
      id: 'CVE-TEST-001',
      package: 'ssl_client',
      ecosystem: 'alpine',
      image: 'python-runtime'
    }
  ], []);
}

test('Related packages map to one existing issue', () => {
  const result = associate(
    findings(), config(), issues()
  );

  assert.equal(result.actions.length, 1);
  assert.equal(result.actions[0].issue, 28);
  assert.equal(result.actions[0].uniqueIdentities, 2);
  assert.equal(result.actions[0].uniqueCVEs.length, 1);
});

test('Individual vulnerability identities preserved', () => {
  const result = associate(
    findings(), config(), issues()
  );

  assert.equal(result.actions[0].findings.length, 2);
});

test('Unchanged family exposure requires no update', () => {
  const initial = associate(
    findings(), config(), issues()
  );

  const existing = issues();
  existing[0].body = initial.actions[0].marker;

  const result = associate(
    findings(), config(), existing
  );

  assert.equal(result.actions[0].action, 'NO_CHANGE');
});

test('Unknown package remains unmatched', () => {
  const input = findings();
  input.actions[0].package = 'unknown-package';

  const result = associate(
    input, config(), issues()
  );

  assert.equal(result.unmatched.length, 1);
});

test('Missing existing issue blocks association', () => {
  assert.throws(() =>
    associate(findings(), config(), [])
  );
});

test('Closed issue without findings preserves closure', () => {
  const existing = issues();
  existing[0].state = 'CLOSED';

  const result = associate(
    reconcile([], []), config(), existing
  );

  assert.equal(result.actions.length, 0);
  assert.equal(result.unmatched.length, 0);
  assert.equal(result.writeAuthorized, false);
  assert.equal(result.closureAuthorized, false);
});

test('Closed issue recurrence requires engineering review', () => {
  const existing = issues();
  existing[0].state = 'CLOSED';

  const result = associate(findings(), config(), existing);

  assert.equal(result.actions.length, 1);
  assert.equal(result.actions[0].action, 'REVIEW_CLOSED_ISSUE');
  assert.equal(result.actions[0].findings.length, 2);
  assert.equal(result.unmatched.length, 0);
  assert.equal(result.actions[0].writeAuthorized, false);
  assert.equal(result.actions[0].closureAuthorized, false);
});

test('Historical exposure marker cannot suppress recurrence', () => {
  const existing = issues();
  const initial = associate(findings(), config(), existing);

  existing[0].state = 'CLOSED';
  existing[0].body = initial.actions[0].marker;

  const result = associate(findings(), config(), existing);

  assert.equal(result.actions[0].action, 'REVIEW_CLOSED_ISSUE');
});

test('Invalid issue state remains rejected', () => {
  const existing = issues();
  existing[0].state = 'UNKNOWN';

  assert.throws(() =>
    associate(findings(), config(), existing)
  );
});

test('Duplicate package association rejected', () => {
  const input = config();
  input.associations[0].packages.push('busybox');

  assert.throws(() =>
    associate(findings(), input, issues())
  );
});

test('Wrong repository rejected', () => {
  const input = config();
  input.repository = 'other/repository';

  assert.throws(() =>
    associate(findings(), input, issues())
  );
});

test('Association does not authorize GitHub writes', () => {
  const result = associate(
    findings(), config(), issues()
  );

  assert.equal(result.writeAuthorized, false);
  assert.equal(result.actions[0].writeAuthorized, false);
});

test('Association does not authorize issue closure', () => {
  const result = associate(
    findings(), config(), issues()
  );

  assert.equal(result.closureAuthorized, false);
});
