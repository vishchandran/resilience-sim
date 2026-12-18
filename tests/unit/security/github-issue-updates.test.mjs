import test from 'node:test';
import assert from 'node:assert/strict';

import {
  renderAssessment,
  mergeAssessment,
  planUpdates
} from '../../../scripts/engineering/security/github-issue-updates.mjs';

function action() {
  return {
    issue: 28,
    engineeringIssue: 'ISS-001',
    family: 'alpine-busybox',
    uniqueCVEs: ['CVE-TEST-001'],
    uniqueIdentities: 1,
    exposures: 1,
    marker:
      '<!-- sec004-family-exposure:' +
      'a'.repeat(64) + ' -->',
    action: 'PROPOSE_EXISTING_ISSUE_UPDATE',
    writeAuthorized: false,
    closureAuthorized: false,
    findings: [{
      id: 'CVE-TEST-001',
      package: 'busybox',
      exposure: [{
        image: 'reference-service',
        severity: 'HIGH',
        installed: '1.0',
        fixed: '1.1'
      }]
    }]
  };
}

function association() {
  return {
    schema_version: 1,
    actions: [action()],
    writeAuthorized: false,
    closureAuthorized: false
  };
}

function issues() {
  return [{
    number: 28,
    title: 'Existing engineering issue',
    state: 'OPEN',
    body: 'Original engineering description'
  }];
}

test('Original engineering description preserved', () => {
  const body = mergeAssessment(
    'Original description',
    renderAssessment(action())
  );

  assert.ok(body.startsWith('Original description'));
});

test('Managed assessment is replaced rather than duplicated', () => {
  const assessment = renderAssessment(action());

  const initial = mergeAssessment(
    'Original description',
    assessment
  );

  const updated = mergeAssessment(initial, assessment);

  assert.equal(updated, initial);
});

test('Manual content after managed section preserved', () => {
  const initial = mergeAssessment(
    'Original description',
    renderAssessment(action())
  ) + '\nManual engineering note';

  const updated = mergeAssessment(
    initial,
    renderAssessment(action())
  );

  assert.ok(updated.endsWith('Manual engineering note'));
});

test('Malformed managed section rejected', () => {
  assert.throws(() =>
    mergeAssessment(
      '<!-- sec004-managed-start -->',
      renderAssessment(action())
    )
  );
});

test('Duplicate managed sections rejected', () => {
  const assessment = renderAssessment(action());

  assert.throws(() =>
    mergeAssessment(
      assessment + '\n' + assessment,
      assessment
    )
  );
});

test('CVE and image exposure retained', () => {
  const assessment = renderAssessment(action());

  assert.ok(assessment.includes('CVE-TEST-001'));
  assert.ok(assessment.includes('reference-service'));
});

test('Existing issue update generated', () => {
  const plan = planUpdates(association(), issues());

  assert.equal(plan.updates.length, 1);
  assert.equal(plan.updates[0].issue, 28);
});

test('Unchanged exposure produces no update', () => {
  const input = association();
  input.actions[0].action = 'NO_CHANGE';

  const plan = planUpdates(input, issues());

  assert.equal(plan.updates.length, 0);
});

test('Closed issue cannot be updated', () => {
  const existing = issues();
  existing[0].state = 'CLOSED';

  assert.throws(() =>
    planUpdates(association(), existing)
  );
});

test('Duplicate issue updates rejected', () => {
  const input = association();
  input.actions.push(action());

  assert.throws(() =>
    planUpdates(input, issues())
  );
});

test('Dry-run never authorizes repository writes', () => {
  const plan = planUpdates(association(), issues());

  assert.equal(plan.mode, 'DRY_RUN');
  assert.equal(plan.writeAuthorized, false);
  assert.equal(plan.updates[0].writeAuthorized, false);
});

test('Issue updates never authorize publication or closure', () => {
  const plan = planUpdates(association(), issues());

  assert.equal(plan.publicationAuthorized, false);
  assert.equal(plan.issueClosureAuthorized, false);
});
