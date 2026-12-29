import test from 'node:test';
import assert from 'node:assert/strict';

import {
  executeIssueRegistration
} from '../../../scripts/engineering/security/execute-issue-registration.mjs';

const REPO = 'vishchandran/resilience-sim';

function fixture() {
  const fingerprint = 'a'.repeat(64);
  const issues = [];
  const journal = [];
  const calls = [];

  const finding = {
    fingerprint,
    id: 'CVE-SYNTHETIC-001',
    package: 'synthetic-package',
    action: 'PROPOSE_NEW_ISSUE',
    writeAuthorized: false,
    exposure: [{
      image: 'reference-service',
      installed: '1.0.0',
      fixed: '1.0.1',
      severity: 'HIGH'
    }]
  };

  const authorization = {
    schema_version: 1,
    repository: REPO,
    mode: 'CONTROLLED_EXECUTION',
    writeAuthorized: true,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false,
    operations: [{
      type: 'REVIEW_NEW_ISSUE',
      fingerprint,
      disposition: 'EXECUTE_NEW_ISSUE',
      authorized: true
    }]
  };

  const options = {
    authorization,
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
    }],

    adapter: {
      async verifyContext() {
        calls.push('verify');
      },

      async listIssues() {
        return structuredClone(issues);
      },

      async getIssue(number) {
        return structuredClone(
          issues.find(item => item.number === number)
        );
      },

      async createIssue({ title, body }) {
        calls.push('create');

        const number = 900001 + issues.length;

        const issue = {
          number,
          title,
          body,
          state: 'open',
          html_url:
            `https://github.com/${REPO}/issues/${number}`
        };

        issues.push(issue);

        return structuredClone(issue);
      },

      async recordResult(result) {
        journal.push(structuredClone(result));
      }
    }
  };

  return { options, issues, journal, calls };
}

test('Authorized new finding creates one issue', async () => {
  const { options, issues, journal } = fixture();

  const result = await executeIssueRegistration(options);

  assert.equal(issues.length, 1);
  assert.equal(journal.length, 1);
  assert.equal(result.authorizedOperations, 1);

  assert.equal(
    result.results[0].result,
    'ISSUE_CREATION_VERIFIED'
  );

  assert.equal(result.pendingRegistrations.length, 1);
  assert.equal(result.publicationAuthorized, false);
  assert.equal(result.issueClosureAuthorized, false);
});

test('Repeated execution recovers without duplicate creation', async () => {
  const { options, issues, calls } = fixture();

  await executeIssueRegistration(options);

  const result = await executeIssueRegistration(options);

  assert.equal(issues.length, 1);

  assert.equal(
    calls.filter(item => item === 'create').length,
    1
  );

  assert.equal(
    result.results[0].result,
    'EXISTING_ISSUE_RECOVERED'
  );
});

test('Unauthorized finding does not create an issue', async () => {
  const { options, issues } = fixture();

  options.authorization.operations[0].authorized = false;
  options.authorization.writeAuthorized = false;

  const result = await executeIssueRegistration(options);

  assert.equal(issues.length, 0);
  assert.equal(result.authorizedOperations, 0);
});

test('Duplicate authorized operation rejected before writes', async () => {
  const { options, issues } = fixture();

  options.authorization.operations.push(
    structuredClone(options.authorization.operations[0])
  );

  await assert.rejects(executeIssueRegistration(options));

  assert.equal(issues.length, 0);
});

test('Missing authorized finding rejected', async () => {
  const { options, issues } = fixture();

  options.findings = [];

  await assert.rejects(executeIssueRegistration(options));

  assert.equal(issues.length, 0);
});

test('Ambiguous finding rejected', async () => {
  const { options, issues } = fixture();

  options.findings.push(
    structuredClone(options.findings[0])
  );

  await assert.rejects(executeIssueRegistration(options));

  assert.equal(issues.length, 0);
});

test('Invalid trusted context prevents creation', async () => {
  const { options, issues } = fixture();

  options.adapter.verifyContext = async () => {
    throw new Error('Main changed');
  };

  await assert.rejects(executeIssueRegistration(options));

  assert.equal(issues.length, 0);
});

test('Publication authorization rejected', async () => {
  const { options, issues } = fixture();

  options.authorization.publicationAuthorized = true;

  await assert.rejects(executeIssueRegistration(options));

  assert.equal(issues.length, 0);
});

test('Missing global write authorization rejected', async () => {
  const { options, issues } = fixture();

  options.authorization.writeAuthorized = false;

  await assert.rejects(executeIssueRegistration(options));

  assert.equal(issues.length, 0);
});

test('Interrupted registration recovered on subsequent run', async () => {
  const { options, issues } = fixture();

  options.adapter.recordResult = async () => {
    throw new Error('Simulated journal interruption');
  };

  await assert.rejects(executeIssueRegistration(options));

  assert.equal(issues.length, 1);

  options.adapter.recordResult = async () => {};

  // Subsequent reconciliation may no longer propose creation.
  options.authorization.operations = [];
  options.authorization.writeAuthorized = false;
  options.findings = [];

  const result = await executeIssueRegistration(options);

  assert.equal(issues.length, 1);
  assert.equal(result.pendingRegistrations.length, 1);

  assert.equal(
    result.pendingRegistrations[0].issue,
    issues[0].number
  );
});

test('Duplicate existing fingerprints prevent execution', async () => {
  const { options, issues } = fixture();

  await executeIssueRegistration(options);

  issues.push({
    ...issues[0],
    number: 900002,
    html_url: `https://github.com/${REPO}/issues/900002`
  });

  await assert.rejects(executeIssueRegistration(options));

  assert.equal(issues.length, 2);
});

test('Registered issue is recognized as completed registration', async () => {
  const { options } = fixture();

  const first = await executeIssueRegistration(options);

  options.register = [
    first.results[0].registerEntry
  ];

  options.authorization.operations = [];
  options.authorization.writeAuthorized = false;
  options.findings = [];

  const result = await executeIssueRegistration(options);

  assert.equal(result.pendingRegistrations.length, 0);
  assert.equal(result.completedRegistrations.length, 1);
});

test('Closed unregistered issue requires review', async () => {
  const { options, issues } = fixture();

  await executeIssueRegistration(options);

  issues[0].state = 'closed';

  await assert.rejects(executeIssueRegistration(options));
});

test('Authorized unmapped finding is deferred without writes', async () => {
  const { options, issues, journal } = fixture();
  options.associations = [];

  const result = await executeIssueRegistration(options);

  assert.equal(issues.length, 0);
  assert.equal(journal.length, 0);
  assert.equal(result.results.length, 0);
  assert.equal(result.ownerReviewRequired.length, 1);
  assert.equal(result.deferredAuthorizedOperations, 1);
});

test('Unauthorized unmapped finding remains visible for review', async () => {
  const { options, issues } = fixture();

  options.associations = [];
  options.authorization.operations = [];
  options.authorization.writeAuthorized = false;

  const result = await executeIssueRegistration(options);

  assert.equal(issues.length, 0);
  assert.equal(result.ownerReviewRequired.length, 1);
  assert.equal(result.authorizedOperations, 0);
});

test('No findings and no mappings completes without writes', async () => {
  const { options, issues } = fixture();

  options.findings = [];
  options.associations = [];
  options.authorization.operations = [];
  options.authorization.writeAuthorized = false;

  const result = await executeIssueRegistration(options);

  assert.equal(issues.length, 0);
  assert.equal(result.ownerReviewRequired.length, 0);
  assert.equal(result.results.length, 0);
});

test('Authorized mapped finding retains V2 target', async () => {
  const { options } = fixture();

  const result = await executeIssueRegistration(options);

  assert.equal(
    result.results[0].registerEntry.Target,
    'Before release authorization — Feb 26, 2027 [R1-G3]'
  );
});
