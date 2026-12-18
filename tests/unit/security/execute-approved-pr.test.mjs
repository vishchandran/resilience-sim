import test from 'node:test';
import assert from 'node:assert/strict';

import {
  executeApprovedPR
} from '../../../scripts/engineering/security/execute-approved-pr.mjs';

function fixture() {
  const calls = [];

  const restrictions = {
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };

  const proposal = {
    schema_version: 1,
    validation: 'PASS',
    humanApprovalRequired: true,
    sourceCommit: 'a'.repeat(40),
    candidateTree: 'b'.repeat(40),
    branch:
      'automation/sec004-registration-' + 'c'.repeat(16),
    files: [
      'docs/00-program-governance/engineering-issues-register.csv',
      'docs/00-program-governance/engineering-issues-register.md'
    ],
    ...restrictions
  };

  const authorization = {
    repository: 'vishchandran/resilience-sim',
    mode: 'CONTROLLED_EXECUTION',
    writeAuthorized: true,
    sourceCommit: proposal.sourceCommit,
    registrationPRAuthorized: true,
    remediationPRAuthorized: false,
    ...restrictions
  };

  const adapter = {
    async verifyContext() {
      calls.push('verify');
    },

    async findOpenPR() {
      calls.push('find');
      return null;
    },

    async ensureCandidateBranch() {
      calls.push('branch');
    },

    async createPR() {
      calls.push('create');
      return { number: 999999 };
    },

    async verifyPR() {
      calls.push('verify-pr');
    }
  };

  return {
    calls,
    options: {
      proposal,
      authorization,
      adapter
    }
  };
}

test('Authorized registration PR execution', async () => {
  const { options, calls } = fixture();

  const result = await executeApprovedPR(options);

  assert.equal(result.result, 'PR_CREATION_VERIFIED');
  assert.equal(result.mergeAuthorized, false);

  assert.deepEqual(calls, [
    'verify', 'find', 'verify', 'branch',
    'verify', 'create', 'verify-pr'
  ]);
});

test('Existing PR recovered without duplicate creation', async () => {
  const { options, calls } = fixture();

  options.adapter.findOpenPR = async () => ({
    number: 999999
  });

  const result = await executeApprovedPR(options);

  assert.equal(result.result, 'EXISTING_PR_RECOVERED');
  assert.ok(!calls.includes('create'));
  assert.ok(!calls.includes('branch'));
});

test('Registration authorization required', async () => {
  const { options, calls } = fixture();

  options.authorization.registrationPRAuthorized = false;

  await assert.rejects(executeApprovedPR(options));
  assert.equal(calls.length, 0);
});

test('Protected file modification rejected', async () => {
  const { options, calls } = fixture();

  options.proposal.files.push(
    'docs/00-program-governance/registers/wbs.csv'
  );

  await assert.rejects(executeApprovedPR(options));
  assert.equal(calls.length, 0);
});

test('Main branch write rejected', async () => {
  const { options, calls } = fixture();

  options.proposal.branch = 'main';

  await assert.rejects(executeApprovedPR(options));
  assert.equal(calls.length, 0);
});

test('Unauthorized merge rejected', async () => {
  const { options } = fixture();

  options.authorization.mergeAuthorized = true;

  await assert.rejects(executeApprovedPR(options));
});

test('Source commit mismatch rejected', async () => {
  const { options } = fixture();

  options.authorization.sourceCommit = 'd'.repeat(40);

  await assert.rejects(executeApprovedPR(options));
});

test('Remediation PR uses separate authorization', async () => {
  const { options } = fixture();

  options.proposal.branch =
    'automation/sec004-remediation-' + 'c'.repeat(16);

  options.proposal.files = [
    'config/security/base-images.json',
    'infra/build/python/Dockerfile'
  ];

  await assert.rejects(executeApprovedPR(options));

  options.authorization.remediationPRAuthorized = true;

  const result = await executeApprovedPR(options);

  assert.equal(result.result, 'PR_CREATION_VERIFIED');
});

test('Changed main prevents branch creation', async () => {
  const { options, calls } = fixture();

  let count = 0;

  options.adapter.verifyContext = async () => {
    count += 1;

    if (count === 2) {
      throw new Error('Main changed');
    }
  };

  await assert.rejects(executeApprovedPR(options));

  assert.ok(!calls.includes('branch'));
  assert.ok(!calls.includes('create'));
});

test('Failed candidate verification prevents PR creation', async () => {
  const { options, calls } = fixture();

  options.adapter.ensureCandidateBranch = async () => {
    throw new Error('Candidate tree mismatch');
  };

  await assert.rejects(executeApprovedPR(options));
  assert.ok(!calls.includes('create'));
});
