import test from 'node:test';
import assert from 'node:assert/strict';

import {
  attemptTitle,
  encodeAttemptRecord,
  decodeAttemptRecord,
  createAttemptLedger,
  withAttemptCredentials
} from '../../../scripts/engineering/security/remediation-attempt-ledger.mjs';

function record(overrides = {}) {
  return {
    schema_version: 1,
    repository: 'vishchandran/resilience-sim',
    workflowId: 459631248,
    platform: 'linux/arm64',
    component: 'python-runtime',
    fingerprint: 'sha256:' + 'a'.repeat(64),
    sourceCommit: 'b'.repeat(40),
    runId: 100,
    runAttempt: 1,
    attemptId: '100-1-python-runtime',
    status: 'IN_PROGRESS',
    failureClass: null,
    qualifiedIdentity: null,
    identityType: null,
    pullRequestNumber: null,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false,
    ...overrides
  };
}

const actor = {
  id: 370834923,
  login: 'resilience-sim-security-automation[bot]',
  type: 'Bot'
};

const timestamp = '2026-12-31T19:00:00Z';

function issue(overrides = {}) {
  return {
    number: 123,
    title: attemptTitle(record()),
    body: encodeAttemptRecord(record()),
    user: actor,
    state: 'open',
    comments: 0,
    created_at: timestamp,
    updated_at: timestamp,
    ...overrides
  };
}

function adapter(issues = [], comments = []) {
  return {
    async listIssues() { return issues; },
    async getIssue(number) { return issues.find(i => i.number === number); },
    async listComments() { return comments; },
    async verifyContext() {},
    async createIssue() {
      throw new Error('Unexpected remote write');
    }
  };
}

test('Record serialization round trip', () => {
  assert.deepEqual(
    decodeAttemptRecord(encodeAttemptRecord(record())),
    record()
  );
});

test('Reject malformed ledger body', () => {
  assert.throws(() => decodeAttemptRecord('invalid'));
});

test('Read valid historical attempt', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter([issue()])
  });

  const history = await ledger.readHistory();

  assert.equal(history.records.length, 1);
  assert.equal(history.records[0].status, 'IN_PROGRESS');
  assert.equal(history.recordValidation, 'PASS');
  assert.equal(history.historyVerified, false);
});

test('Ignore unrelated engineering issues', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter([{title: 'ISS-018', body: 'Engineering'}])
  });

  assert.equal((await ledger.readHistory()).records.length, 0);
});

test('Reject forged attempt author', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter([issue({
      user: {...actor, id: 1}
    })])
  });

  await assert.rejects(ledger.readHistory());
});

test('Reject edited attempt entry', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter([issue({
      updated_at: '2027-01-01T00:00:00Z'
    })])
  });

  await assert.rejects(ledger.readHistory());
});

test('Reject duplicate attempt identities', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter([issue(), issue({number: 124})])
  });

  await assert.rejects(ledger.readHistory());
});

test('Reject closed attempt ledger issue', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter([issue({state: 'closed'})])
  });

  await assert.rejects(ledger.readHistory());
});

test('Reject missing comment history', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter([issue({comments: 1})])
  });

  await assert.rejects(ledger.readHistory());
});

test('Read valid failure transition', async () => {
  const failure = record({
    status: 'FAILED',
    failureClass: 'TRANSIENT_INFRASTRUCTURE'
  });

  const ledger = createAttemptLedger({
    adapter: adapter(
      [issue({comments: 1})],
      [{
        id: 456,
        body: encodeAttemptRecord(failure),
        user: actor,
        created_at: timestamp,
        updated_at: timestamp
      }]
    )
  });

  const history = await ledger.readHistory();

  assert.equal(history.records[0].status, 'FAILED');
  assert.equal(
    history.records[0].failureClass,
    'TRANSIENT_INFRASTRUCTURE'
  );
});

test('Empty ledger is not verified history', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter()
  });

  const plan = await ledger.planRegistration(record());

  assert.equal(plan.retry.decision, 'HOLD_UNVERIFIED_HISTORY');
  assert.equal(plan.registrationAuthorized, false);
});

test('Write switch alone cannot authorize registration', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter(),
    writesEnabled: true
  });

  await assert.rejects(
    ledger.registerAttempt(record()),
    /Verified history and activation required/
  );
});

test('Restricted credential revoked after successful operation', async () => {
  let revoked = false;

  const result = await withAttemptCredentials(
    async token => {
      assert.equal(token, 'synthetic-test-token');
      return 'PASS';
    },
    {
      async authenticate(profile) {
        assert.equal(profile, 'attempt-registration');

        return {
          token: 'synthetic-test-token',
          repository: 'vishchandran/resilience-sim',
          installationId: 194606053,
          profile,
          permissions: {
            issues: 'write',
            metadata: 'read'
          }
        };
      },
      async revoke() { revoked = true; }
    }
  );

  assert.equal(result, 'PASS');
  assert.equal(revoked, true);
});

test('Credential revoked after failed operation', async () => {
  let revoked = false;

  await assert.rejects(withAttemptCredentials(
    async () => { throw new Error('Synthetic failure'); },
    {
      async authenticate(profile) {
        return {
          token: 'synthetic-test-token',
          repository: 'vishchandran/resilience-sim',
          installationId: 194606053,
          profile,
          permissions: {
            issues: 'write',
            metadata: 'read'
          }
        };
      },
      async revoke() { revoked = true; }
    }
  ));

  assert.equal(revoked, true);
});

test('Excess token permissions rejected and revoked', async () => {
  let revoked = false;

  await assert.rejects(withAttemptCredentials(
    async () => assert.fail('Operation must not execute'),
    {
      async authenticate(profile) {
        return {
          token: 'synthetic-test-token',
          repository: 'vishchandran/resilience-sim',
          installationId: 194606053,
          profile,
          permissions: {
            issues: 'write',
            metadata: 'read',
            contents: 'write'
          }
        };
      },
      async revoke() { revoked = true; }
    }
  ));

  assert.equal(revoked, true);
});

import {
  createGitHubAttemptAdapter
} from '../../../scripts/engineering/security/remediation-attempt-ledger.mjs';

function apiAdapter(fetchImpl) {
  return createGitHubAttemptAdapter({
    token: 'synthetic-test-token',
    async verifyContext() {},
    fetchImpl,
    async wait() {}
  });
}

function response(data, status = 200, link = null) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get(name) {
        return name === 'link' ? link : null;
      }
    },
    async json() { return data; }
  };
}

test('GitHub adapter uses authenticated GET only', async () => {
  const api = apiAdapter(async (url, options) => {
    assert.equal(options.method, 'GET');
    assert.equal(options.redirect, 'error');

    assert.equal(
      options.headers.Authorization,
      'Bearer synthetic-test-token'
    );

    assert.ok(url.startsWith(
      'https://api.github.com/repos/vishchandran/resilience-sim/issues'
    ));

    return response([issue()]);
  });

  assert.equal((await api.listIssues()).length, 1);
});

test('GitHub adapter retrieves all issue pages', async () => {
  let calls = 0;

  const api = apiAdapter(async () => {
    calls++;

    if (calls === 1) {
      return response(
        [issue()],
        200,
        '<https://api.github.com/repos/vishchandran/resilience-sim/issues?page=2>; rel="next"'
      );
    }

    return response([issue({number: 124})]);
  });

  assert.equal((await api.listIssues()).length, 2);
  assert.equal(calls, 2);
});

test('Reject pagination to external host', async () => {
  let calls = 0;

  const api = apiAdapter(async () => {
    calls++;

    return response(
      [],
      200,
      '<https://example.com/issues?page=2>; rel="next"'
    );
  });

  await assert.rejects(api.listIssues());
  assert.equal(calls, 1);
});

test('Reject pagination to unrelated endpoint', async () => {
  const api = apiAdapter(async () => response(
    [],
    200,
    '<https://api.github.com/user>; rel="next"'
  ));

  await assert.rejects(api.listIssues());
});

test('Bound transient API retries', async () => {
  let calls = 0;

  const api = apiAdapter(async () => {
    calls++;
    return response([], 503);
  });

  await assert.rejects(api.listIssues());
  assert.equal(calls, 3);
});

test('Authentication failures are not retried', async () => {
  let calls = 0;

  const api = apiAdapter(async () => {
    calls++;
    return response([], 401);
  });

  await assert.rejects(api.listIssues());
  assert.equal(calls, 1);
});

test('Recover from transient read failure', async () => {
  let calls = 0;

  const api = apiAdapter(async () => {
    calls++;

    return calls === 1
      ? response([], 503)
      : response([issue()]);
  });

  assert.equal((await api.listIssues()).length, 1);
  assert.equal(calls, 2);
});

test('Read exact issue identity', async () => {
  const api = apiAdapter(async () => response(issue()));

  assert.equal((await api.getIssue(123)).number, 123);
});

test('Reject mismatched issue identity', async () => {
  const api = apiAdapter(async () => response(issue()));

  await assert.rejects(api.getIssue(999));
});

test('Read issue comments', async () => {
  const api = apiAdapter(async url => {
    assert.ok(url.includes('/issues/123/comments'));
    return response([]);
  });

  assert.deepEqual(await api.listComments(123), []);
});

test('Live adapter rejects all registration writes', async () => {
  const api = apiAdapter(async () => {
    assert.fail('Network request must not execute');
  });

  await assert.rejects(
    api.createIssue({title: 'test', body: 'test'}),
    /registration remains disabled/
  );
});

test('Integrated API ledger retains fail-closed history', async () => {
  const api = apiAdapter(async url => {
    const pathname = new URL(url).pathname;

    if (pathname.endsWith('/issues/123/comments')) {
      return response([]);
    }

    if (pathname.endsWith('/issues/123')) {
      return response(issue());
    }

    if (pathname.endsWith('/issues')) {
      return response([issue()]);
    }

    assert.fail('Unexpected simulated GitHub endpoint');
  });

  const ledger = createAttemptLedger({adapter: api});
  const history = await ledger.readHistory();

  assert.equal(history.records.length, 1);
  assert.equal(history.historyVerified, false);
  assert.equal(history.executionAuthorized, false);
});

test('Accept issue activity caused by valid transition comment', async () => {
  const updated = '2026-12-31T19:10:00Z';

  const ledger = createAttemptLedger({
    adapter: adapter(
      [issue({
        comments: 1,
        updated_at: updated
      })],
      [{
        id: 501,
        body: encodeAttemptRecord(record({
          status: 'FAILED',
          failureClass: 'TRANSIENT_INFRASTRUCTURE'
        })),
        user: actor,
        created_at: updated,
        updated_at: updated
      }]
    )
  });

  const history = await ledger.readHistory();

  assert.equal(history.records[0].status, 'FAILED');
  assert.equal(history.historyVerified, false);
});

test('Reject issue mutation during retrieval', async () => {
  const api = adapter([issue()]);

  api.getIssue = async () => issue({
    body: 'Unexpected modification'
  });

  const ledger = createAttemptLedger({adapter: api});

  await assert.rejects(
    ledger.readHistory(),
    /Ledger issue changed during retrieval/
  );
});

test('Reject edited transition comment', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter(
      [issue({comments: 1})],
      [{
        id: 502,
        body: encodeAttemptRecord(record({
          status: 'FAILED',
          failureClass: 'UNKNOWN'
        })),
        user: actor,
        created_at: timestamp,
        updated_at: '2027-01-01T00:00:00Z'
      }]
    )
  });

  await assert.rejects(ledger.readHistory());
});

test('Reject transition predating initial attempt', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter(
      [issue({comments: 1})],
      [{
        id: 503,
        body: encodeAttemptRecord(record({
          status: 'FAILED',
          failureClass: 'UNKNOWN'
        })),
        user: actor,
        created_at: '2026-12-30T00:00:00Z',
        updated_at: '2026-12-30T00:00:00Z'
      }]
    )
  });

  await assert.rejects(
    ledger.readHistory(),
    /Ledger comment chronology invalid/
  );
});

import {
  validateMigrationCheckpoint,
  readMigrationCheckpoint
} from '../../../scripts/engineering/security/remediation-attempt-ledger.mjs';

function migrationFixture() {
  return readMigrationCheckpoint();
}

test('Accepted migration policy validates', () => {
  const result = validateMigrationCheckpoint(
    migrationFixture()
  );

  assert.equal(result.migrationAccepted, true);
  assert.equal(result.historicalRunCount, 34);
  assert.equal(result.maximumAttempts, 2);
});

test('Migration acceptance does not verify history', () => {
  const result = validateMigrationCheckpoint(
    migrationFixture()
  );

  assert.equal(result.historyVerified, false);
  assert.equal(result.registrationAuthorized, false);
  assert.equal(result.executionAuthorized, false);
});

test('Reject unaccepted migration', () => {
  const migration = migrationFixture();

  migration.status = 'PROPOSED_PENDING_ACCEPTANCE';

  assert.throws(() =>
    validateMigrationCheckpoint(migration)
  );
});

test('Reject unauthorized retry expansion', () => {
  const migration = migrationFixture();

  migration.retry_policy.maximum_automatic_retries = 3;

  assert.throws(() =>
    validateMigrationCheckpoint(migration)
  );
});

test('Reject missing historical run', () => {
  const migration = migrationFixture();

  migration.historical_workflow_runs.pop();

  assert.throws(() =>
    validateMigrationCheckpoint(migration)
  );
});

test('Reject duplicate historical run', () => {
  const migration = migrationFixture();

  migration.historical_workflow_runs[1] =
    migration.historical_workflow_runs[0];

  assert.throws(() =>
    validateMigrationCheckpoint(migration)
  );
});

test('Reject activation through migration configuration', () => {
  const migration = migrationFixture();

  migration.controls.activation_authorized = true;

  assert.throws(() =>
    validateMigrationCheckpoint(migration)
  );
});

test('Reject unsupported historical completeness assertion', () => {
  const migration = migrationFixture();

  migration.controls.historical_completeness_verified = true;

  assert.throws(() =>
    validateMigrationCheckpoint(migration)
  );
});

test('Registration planning consumes accepted migration', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter(),
    migration: migrationFixture()
  });

  const plan = await ledger.planRegistration(record());

  assert.equal(plan.migrationAccepted, true);
  assert.equal(plan.migrationPolicy.maximumAttempts, 2);
  assert.equal(plan.registrationAuthorized, false);
});

test('Migration acceptance alone cannot permit remote writes', async () => {
  const ledger = createAttemptLedger({
    adapter: adapter(),
    migration: migrationFixture(),
    writesEnabled: true
  });

  await assert.rejects(
    ledger.registerAttempt(record()),
    /Verified history and activation required/
  );
});
