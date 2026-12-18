import test from 'node:test';
import assert from 'node:assert/strict';

import {
  findConflicts,
  createPRAdapter
} from '../../../scripts/engineering/security/github-pr-adapter.mjs';

const proposal = {
  schema_version: 1,
  validation: 'PASS',
  branch:
    'automation/sec004-remediation-' + 'a'.repeat(16),
  sourceCommit: 'b'.repeat(40),
  candidateTree: 'c'.repeat(40),
  files: ['infra/build/python/Dockerfile'],
  humanApprovalRequired: true,
  mergeAuthorized: false,
  publicationAuthorized: false,
  deploymentAuthorized: false,
  issueClosureAuthorized: false
};

function fixture(writesEnabled = false) {
  const calls = [];

  const options = {
    writesEnabled,

    async verifyContext() {
      calls.push('verify');
    },

    async request(args) {
      calls.push(args);
      return [[]];
    },

    git(args) {
      calls.push(args);
      return '';
    }
  };

  return {
    options,
    calls,
    adapter: createPRAdapter(options)
  };
}

test('Overlapping PR detected', () => {
  const result = findConflicts([{
    number: 19,
    headRefName: 'fix/alpine',
    files: [{
      path: 'infra/build/python/Dockerfile'
    }]
  }], proposal);

  assert.equal(result.length, 1);
  assert.equal(result[0].number, 19);
});

test('Unrelated PR does not block proposal', () => {
  assert.deepEqual(findConflicts([{
    number: 25,
    headRefName: 'dependabot/example',
    files: [{ path: 'README.md' }]
  }], proposal), []);
});

test('Own automation branch excluded', () => {
  assert.deepEqual(findConflicts([{
    number: 50,
    headRefName: proposal.branch,
    files: proposal.files.map(path => ({ path }))
  }], proposal), []);
});

test('Branch creation disabled by default', async () => {
  const { adapter, calls } = fixture();

  await assert.rejects(
    adapter.ensureCandidateBranch(proposal)
  );

  assert.equal(calls.length, 0);
});

test('PR creation disabled by default', async () => {
  const { adapter, calls } = fixture();

  await assert.rejects(
    adapter.createPR(proposal)
  );

  assert.equal(calls.length, 0);
});

test('Direct main branch write rejected', async () => {
  const { adapter, calls } = fixture(true);

  await assert.rejects(
    adapter.ensureCandidateBranch({
      ...proposal,
      branch: 'main'
    })
  );

  assert.equal(calls.length, 0);
});

test('Publication authorization rejected', async () => {
  const { adapter } = fixture(true);

  await assert.rejects(
    adapter.createPR({
      ...proposal,
      publicationAuthorized: true
    })
  );
});

test('Changed main prevents execution', async () => {
  const { options, calls } = fixture(true);

  options.verifyContext = async () => {
    throw new Error('Main changed');
  };

  await assert.rejects(
    createPRAdapter(options)
      .ensureCandidateBranch(proposal)
  );

  assert.equal(calls.length, 0);
});

test('No existing PR returns null', async () => {
  const { adapter } = fixture();

  assert.equal(
    await adapter.findOpenPR(proposal.branch),
    null
  );
});

test('Duplicate automation PRs rejected', async () => {
  const { options } = fixture();

  const pr = {
    head: {
      ref: proposal.branch,
      repo: {
        full_name: 'vishchandran/resilience-sim'
      }
    }
  };

  options.request = async () => [[pr, pr]];

  await assert.rejects(
    createPRAdapter(options)
      .findOpenPR(proposal.branch)
  );
});

test('Overlapping PR prevents branch creation', async () => {
  const { options, calls } = fixture(true);

  options.request = async args => {
    if (args.at(-1).includes('/files?')) {
      return [[{
        filename: proposal.files[0]
      }]];
    }

    return [[{
      number: 19,
      changed_files: 1,
      head: {
        ref: 'fix/alpine',
        repo: {
          full_name: 'vishchandran/resilience-sim'
        }
      }
    }]];
  };

  await assert.rejects(
    createPRAdapter(options)
      .ensureCandidateBranch(proposal),
    /Overlapping open PRs/
  );

  assert.deepEqual(calls, ['verify']);
});

test('Existing branch with different tree rejected', async () => {
  const { options } = fixture(true);

  options.git = () =>
    `${'d'.repeat(40)}\trefs/heads/${proposal.branch}`;

  options.request = async args => {
    if (args.at(-1).includes('/git/commits/')) {
      return {
        sha: 'd'.repeat(40),
        tree: { sha: 'e'.repeat(40) },
        parents: [{ sha: proposal.sourceCommit }]
      };
    }

    return [[]];
  };

  await assert.rejects(
    createPRAdapter(options)
      .ensureCandidateBranch(proposal)
  );
});
