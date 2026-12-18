import test from 'node:test';
import assert from 'node:assert/strict';

import {
  createIssueAdapter
} from '../../../scripts/engineering/security/github-issue-adapter.mjs';

const REPO = 'vishchandran/resilience-sim';

const fingerprint = 'a'.repeat(64);

const issue = {
  number: 900001,
  title: 'Synthetic vulnerability',
  state: 'open',
  html_url:
    `https://github.com/${REPO}/issues/900001`,
  body:
    `<!-- sec004-fingerprint:${fingerprint} -->\n` +
    '<!-- sec004-registration:pending -->'
};

function fixture(writesEnabled = false) {
  const calls = [];
  const journal = [];

  const options = {
    writesEnabled,

    async verifyContext() {
      calls.push({ type: 'verify' });
    },

    async request(args, payload) {
      calls.push({
        type: 'request',
        args,
        payload
      });

      if (args.includes('--paginate')) {
        return [
          [issue],
          [{
            number: 900002,
            pull_request: {}
          }]
        ];
      }

      return structuredClone(issue);
    },

    async record(result) {
      journal.push(result);
    }
  };

  return {
    options,
    calls,
    journal,
    adapter: createIssueAdapter(options)
  };
}

test('Issue listing excludes pull requests', async () => {
  const { adapter } = fixture();

  const issues = await adapter.listIssues();

  assert.equal(issues.length, 1);
  assert.equal(issues[0].number, issue.number);
});

test('Issue retrieval uses restricted repository', async () => {
  const { adapter, calls } = fixture();

  await adapter.getIssue(issue.number);

  assert.deepEqual(calls[0].args, [
    'api',
    `repos/${REPO}/issues/${issue.number}`
  ]);
});

test('Invalid issue number rejected', async () => {
  const { adapter, calls } = fixture();

  await assert.rejects(adapter.getIssue(-1));
  await assert.rejects(adapter.getIssue('900001'));

  assert.equal(calls.length, 0);
});

test('Issue creation disabled by default', async () => {
  const { adapter, calls } = fixture();

  await assert.rejects(adapter.createIssue({
    title: issue.title,
    body: issue.body
  }));

  assert.equal(calls.length, 0);
});

test('Enabled creation verifies context before POST', async () => {
  const { adapter, calls } = fixture(true);

  const created = await adapter.createIssue({
    title: issue.title,
    body: issue.body
  });

  assert.equal(created.number, issue.number);
  assert.equal(calls[0].type, 'verify');

  assert.deepEqual(calls[1].args, [
    'api',
    '--method', 'POST',
    `repos/${REPO}/issues`,
    '--input', '-'
  ]);

  assert.deepEqual(calls[1].payload, {
    title: issue.title,
    body: issue.body
  });
});

test('Missing fingerprint rejected before POST', async () => {
  const { adapter, calls } = fixture(true);

  await assert.rejects(adapter.createIssue({
    title: issue.title,
    body: 'Missing fingerprint'
  }));

  assert.equal(calls.length, 0);
});

test('Duplicate fingerprint rejected before POST', async () => {
  const { adapter, calls } = fixture(true);

  await assert.rejects(adapter.createIssue({
    title: issue.title,
    body: issue.body + '\n' + issue.body
  }));

  assert.equal(calls.length, 0);
});

test('Missing registration marker rejected', async () => {
  const { adapter, calls } = fixture(true);

  await assert.rejects(adapter.createIssue({
    title: issue.title,
    body: `<!-- sec004-fingerprint:${fingerprint} -->`
  }));

  assert.equal(calls.length, 0);
});

test('Invalid context prevents POST', async () => {
  const { options, calls } = fixture(true);

  options.verifyContext = async () => {
    throw new Error('Main changed');
  };

  const adapter = createIssueAdapter(options);

  await assert.rejects(adapter.createIssue({
    title: issue.title,
    body: issue.body
  }));

  assert.equal(calls.length, 0);
});

test('Unexpected repository response rejected', async () => {
  const { options } = fixture(true);

  options.request = async () => ({
    ...issue,
    html_url:
      'https://github.com/other/repository/issues/900001'
  });

  const adapter = createIssueAdapter(options);

  await assert.rejects(adapter.getIssue(issue.number));

  await assert.rejects(adapter.createIssue({
    title: issue.title,
    body: issue.body
  }));
});

test('Closed issue creation response rejected', async () => {
  const { options } = fixture(true);

  options.request = async () => ({
    ...issue,
    state: 'closed'
  });

  const adapter = createIssueAdapter(options);

  await assert.rejects(adapter.createIssue({
    title: issue.title,
    body: issue.body
  }));
});

test('Registration result retained in journal', async () => {
  const { adapter, journal } = fixture();

  const result = {
    schema_version: 1,
    issue: issue.number,
    fingerprint,
    registrationStatus:
      'PENDING_GOVERNANCE_APPROVAL',
    publicationAuthorized: false,
    issueClosureAuthorized: false
  };

  await adapter.recordResult(result);

  assert.equal(journal.length, 1);
  assert.deepEqual(journal[0], result);
});

test('Unauthorized closure evidence rejected', async () => {
  const { adapter, journal } = fixture();

  await assert.rejects(adapter.recordResult({
    schema_version: 1,
    issue: issue.number,
    fingerprint,
    registrationStatus:
      'PENDING_GOVERNANCE_APPROVAL',
    publicationAuthorized: false,
    issueClosureAuthorized: true
  }));

  assert.equal(journal.length, 0);
});
