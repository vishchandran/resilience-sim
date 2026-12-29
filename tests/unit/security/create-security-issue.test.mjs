import test from 'node:test';
import assert from 'node:assert/strict';

import {
  planRegistration
} from '../../../scripts/engineering/security/plan-issue-registration.mjs';

import {
  createOrRecoverIssue,
  renderIssue
} from '../../../scripts/engineering/security/create-security-issue.mjs';

const REPO = 'vishchandran/resilience-sim';

function fixture() {
  const finding = {
    fingerprint: 'a'.repeat(64),
    id: 'CVE-TEST-001',
    package: 'test-package',
    action: 'PROPOSE_NEW_ISSUE',
    writeAuthorized: false,
    exposure: [{
      image: 'reference-service',
      installed: '1.0',
      fixed: '1.1',
      severity: 'HIGH'
    }]
  };

  const registration = planRegistration({
    findings: [finding],
    register: [],
    catalogue: {
      'R1-G3': {
        id: 'R1-G3',
        date: '2027-02-26',
        status: 'Planned',
        target: 'Before release authorization — Feb 26, 2027 [R1-G3]'
      }
    },
    associations: [{
      image: 'reference-service',
      approved: true,
      productionExposure: false,
      targetIds: ['R1-G3']
    }]
  }).registrations[0];

  const authorization = {
    repository: REPO,
    mode: 'CONTROLLED_EXECUTION',
    writeAuthorized: true,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false,
    operations: [{
      type: 'REVIEW_NEW_ISSUE',
      fingerprint: finding.fingerprint,
      disposition: 'EXECUTE_NEW_ISSUE',
      authorized: true
    }]
  };

  const issues = [];
  let writes = 0;

  const adapter = {
    async verifyContext() {},
    async listIssues() {
      return issues;
    },
    async getIssue(number) {
      return issues.find(item => item.number === number);
    },
    async createIssue({ title, body }) {
      writes += 1;

      const issue = {
        number: 999,
        state: 'open',
        title,
        body,
        html_url: `https://github.com/${REPO}/issues/999`
      };

      issues.push(issue);
      return issue;
    }
  };

  return {
    finding,
    registration,
    authorization,
    adapter,
    issues,
    writes: () => writes
  };
}

test('New issue created and verified', async () => {
  const input = fixture();
  const result = await createOrRecoverIssue(input);

  assert.equal(result.issue, 999);
  assert.equal(result.result, 'ISSUE_CREATION_VERIFIED');
  assert.equal(input.writes(), 1);
});

test('Repeated execution recovers existing issue', async () => {
  const input = fixture();

  await createOrRecoverIssue(input);
  const result = await createOrRecoverIssue(input);

  assert.equal(result.result, 'EXISTING_ISSUE_RECOVERED');
  assert.equal(input.writes(), 1);
});

test('Interrupted registration is recoverable', async () => {
  const input = fixture();

  await createOrRecoverIssue(input);
  const result = await createOrRecoverIssue(input);

  assert.equal(
    result.registrationStatus,
    'PENDING_GOVERNANCE_APPROVAL'
  );

  assert.ok(result.registerEntry.Ref.endsWith('/999'));
  assert.equal(input.writes(), 1);
});

test('Unauthorized operation rejected', async () => {
  const input = fixture();
  input.authorization.operations[0].authorized = false;

  await assert.rejects(createOrRecoverIssue(input));
  assert.equal(input.writes(), 0);
});

test('Dry-run cannot create issue', async () => {
  const input = fixture();
  input.authorization.mode = 'DRY_RUN';

  await assert.rejects(createOrRecoverIssue(input));
  assert.equal(input.writes(), 0);
});

test('Duplicate existing fingerprints rejected', async () => {
  const input = fixture();

  await createOrRecoverIssue(input);

  input.issues.push({
    ...input.issues[0],
    number: 1000
  });

  await assert.rejects(createOrRecoverIssue(input));
  assert.equal(input.writes(), 1);
});

test('Closed matching issue requires review', async () => {
  const input = fixture();

  await createOrRecoverIssue(input);
  input.issues[0].state = 'closed';

  await assert.rejects(createOrRecoverIssue(input));
  assert.equal(input.writes(), 1);
});

test('Legacy vulnerability issue prevents duplicate', async () => {
  const input = fixture();

  input.issues.push({
    number: 1000,
    state: 'open',
    title: input.finding.id,
    body: 'Existing engineering issue'
  });

  await assert.rejects(createOrRecoverIssue(input));
  assert.equal(input.writes(), 0);
});

test('Changed execution context prevents writes', async () => {
  const input = fixture();

  input.adapter.verifyContext = async () => {
    throw new Error('Source changed');
  };

  await assert.rejects(createOrRecoverIssue(input));
  assert.equal(input.writes(), 0);
});

test('Incorrect created issue reference rejected', async () => {
  const input = fixture();

  input.adapter.getIssue = async () => ({
    number: 999,
    state: 'open',
    body: 'Incorrect issue',
    html_url: `https://github.com/${REPO}/issues/999`
  });

  await assert.rejects(createOrRecoverIssue(input));
});

test('Issue includes durable fingerprint', () => {
  const input = fixture();

  const body = renderIssue(
    input.registration,
    input.finding
  );

  assert.ok(body.includes(input.registration.marker));
  assert.ok(body.includes('sec004-registration:pending'));
});

test('Issue content escapes injected HTML and mentions', () => {
  const input = fixture();

  input.finding.exposure[0].installed =
    '<script>@someone</script>';

  const body = renderIssue(
    input.registration,
    input.finding
  );

  assert.ok(!body.includes('<script>'));
  assert.ok(!body.includes('@someone'));
});

test('Issue creation does not authorize closure', async () => {
  const result = await createOrRecoverIssue(fixture());

  assert.equal(result.issueClosureAuthorized, false);
  assert.equal(result.publicationAuthorized, false);
});

test('Fingerprint mismatch prevents issue creation', async () => {
  const input = fixture();
  input.finding.fingerprint = 'b'.repeat(64);

  await assert.rejects(createOrRecoverIssue(input));
  assert.equal(input.writes(), 0);
});
