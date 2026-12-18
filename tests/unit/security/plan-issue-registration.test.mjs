import test from 'node:test';
import assert from 'node:assert/strict';

import {
  planRegistration,
  bindIssueReference
} from '../../../scripts/engineering/security/plan-issue-registration.mjs';

function fixture() {
  return {
    findings: [{
      fingerprint: 'a'.repeat(64),
      action: 'PROPOSE_NEW_ISSUE',
      id: 'CVE-TEST-001',
      package: 'test-package',
      writeAuthorized: false,
      exposure: [{
        image: 'reference-service',
        installed: '1.0',
        fixed: '1.1',
        severity: 'HIGH'
      }]
    }],
    register: [{
      ID: 'ISS-012',
      Ref: 'https://github.com/vishchandran/resilience-sim/issues/27'
    }],
    target: 'Before Pre-Prod — Mar 15, 2027 [LIFE-G3]'
  };
}

test('Next engineering issue ID allocated', () => {
  const result = planRegistration(fixture());
  assert.equal(
    result.registrations[0].registerEntry.ID,
    'ISS-013'
  );
});

test('Highest severity determines priority', () => {
  const input = fixture();

  input.findings[0].exposure.push({
    image: 'python-runtime',
    installed: '1.0',
    fixed: '1.1',
    severity: 'CRITICAL'
  });

  assert.equal(
    planRegistration(input)
      .registrations[0].registerEntry.Priority,
    'Critical'
  );
});

test('Duplicate fingerprint rejected', () => {
  const input = fixture();
  input.findings.push(input.findings[0]);
  assert.throws(() => planRegistration(input));
});

test('Duplicate register ID rejected', () => {
  const input = fixture();
  input.register.push(input.register[0]);
  assert.throws(() => planRegistration(input));
});

test('Existing issue cannot be registered as new', () => {
  const input = fixture();
  input.findings[0].action = 'NO_CHANGE';
  assert.throws(() => planRegistration(input));
});

test('Invalid target rejected', () => {
  const input = fixture();
  input.target = 'Unknown';
  assert.throws(() => planRegistration(input));
});

test('Unknown severity value rejected', () => {
  const input = fixture();
  input.findings[0].exposure[0].severity = 'INVALID';
  assert.throws(() => planRegistration(input));
});

test('Empty exposure rejected', () => {
  const input = fixture();
  input.findings[0].exposure = [];
  assert.throws(() => planRegistration(input));
});

test('Registration does not authorize writes', () => {
  const result = planRegistration(fixture());
  assert.equal(result.writeAuthorized, false);
  assert.equal(result.governanceApprovalRequired, true);
  assert.equal(result.publicationAuthorized, false);
  assert.equal(result.issueClosureAuthorized, false);
});

function issue(registration) {
  return {
    number: 999,
    state: 'open',
    html_url:
      'https://github.com/vishchandran/resilience-sim/issues/999',
    body: registration.marker
  };
}

test('Verified issue reference bound to register', () => {
  const registration =
    planRegistration(fixture()).registrations[0];

  const row = bindIssueReference(
    registration,
    issue(registration)
  );

  assert.equal(row.ID, 'ISS-013');
  assert.ok(row.Ref.endsWith('/999'));
});

test('Incorrect fingerprint rejected', () => {
  const registration =
    planRegistration(fixture()).registrations[0];

  const current = issue(registration);
  current.body = 'Unrelated issue';

  assert.throws(() =>
    bindIssueReference(registration, current)
  );
});

test('Closed issue rejected', () => {
  const registration =
    planRegistration(fixture()).registrations[0];

  const current = issue(registration);
  current.state = 'closed';

  assert.throws(() =>
    bindIssueReference(registration, current)
  );
});

test('Incorrect repository rejected', () => {
  const registration =
    planRegistration(fixture()).registrations[0];

  const current = issue(registration);
  current.html_url =
    'https://github.com/other/repo/issues/999';

  assert.throws(() =>
    bindIssueReference(registration, current)
  );
});

test('No new findings produces no registrations', () => {
  const input = fixture();
  input.findings = [];

  assert.equal(
    planRegistration(input).registrations.length,
    0
  );
});
