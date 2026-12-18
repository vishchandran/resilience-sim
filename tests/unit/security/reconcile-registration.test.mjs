import test from 'node:test';
import assert from 'node:assert/strict';

import {
  reconcileRegistration
} from '../../../scripts/engineering/security/reconcile-registration.mjs';

const REF =
  'https://github.com/vishchandran/resilience-sim/issues/999';

function fixture() {
  return {
    issues: [{
      number: 999,
      title: 'Synthetic vulnerability',
      state: 'open',
      html_url: REF,
      body:
        `<!-- sec004-fingerprint:${'a'.repeat(64)} -->\n` +
        '<!-- sec004-registration:pending -->'
    }],
    register: []
  };
}

test('Unregistered issue recovered', () => {
  const result = reconcileRegistration(fixture());
  assert.equal(result.pending.length, 1);
  assert.equal(result.pending[0].issue, 999);
});

test('Registered issue is not registered again', () => {
  const input = fixture();

  input.register.push({
    ID: 'ISS-013',
    Ref: REF
  });

  const result = reconcileRegistration(input);

  assert.equal(result.pending.length, 0);
  assert.equal(result.completed.length, 1);
});

test('Closed unregistered issue requires review', () => {
  const input = fixture();
  input.issues[0].state = 'closed';

  const result = reconcileRegistration(input);

  assert.equal(result.pending.length, 0);
  assert.equal(result.review.length, 1);
});

test('Duplicate fingerprints rejected', () => {
  const input = fixture();

  input.issues.push({
    ...input.issues[0],
    number: 1000
  });

  assert.throws(() => reconcileRegistration(input));
});

test('Duplicate register references rejected', () => {
  const input = fixture();

  input.register = [
    { ID: 'ISS-013', Ref: REF },
    { ID: 'ISS-014', Ref: REF }
  ];

  assert.throws(() => reconcileRegistration(input));
});

test('Missing registration marker requires review', () => {
  const input = fixture();

  input.issues[0].body =
    `<!-- sec004-fingerprint:${'a'.repeat(64)} -->`;

  const result = reconcileRegistration(input);

  assert.equal(result.pending.length, 0);
  assert.equal(result.review.length, 1);
});

test('Unmanaged issue ignored', () => {
  const input = fixture();
  input.issues[0].body = 'Manual engineering issue';

  const result = reconcileRegistration(input);

  assert.equal(result.pending.length, 0);
  assert.equal(result.review.length, 0);
});

test('Pull requests ignored', () => {
  const input = fixture();
  input.issues[0].pull_request = {};

  assert.equal(
    reconcileRegistration(input).pending.length,
    0
  );
});

test('Incorrect repository reference rejected', () => {
  const input = fixture();

  input.issues[0].html_url =
    'https://github.com/other/repo/issues/999';

  assert.throws(() => reconcileRegistration(input));
});

test('Multiple fingerprint markers rejected', () => {
  const input = fixture();

  input.issues[0].body +=
    `\n<!-- sec004-fingerprint:${'b'.repeat(64)} -->`;

  assert.throws(() => reconcileRegistration(input));
});

test('Reconciliation cannot authorize writes', () => {
  const result = reconcileRegistration(fixture());

  assert.equal(result.writeAuthorized, false);
  assert.equal(result.governanceApprovalRequired, true);
  assert.equal(result.publicationAuthorized, false);
  assert.equal(result.issueClosureAuthorized, false);
});

test('Empty inventory produces no operations', () => {
  const result = reconcileRegistration({
    issues: [],
    register: []
  });

  assert.equal(result.pending.length, 0);
  assert.equal(result.completed.length, 0);
  assert.equal(result.review.length, 0);
});
