import assert from 'node:assert/strict';
import fs from 'node:fs';

import {
  validateAttemptRecord,
  validateAttemptTransition,
  validateAttemptAuthor
} from './remediation-attempt-record.mjs';

import {
  evaluateRemediationRetry
} from './evaluate-qualification-reuse.mjs';

import {
  createInstallationToken,
  revokeInstallationToken
} from './github-app-auth.mjs';

const REPO = 'vishchandran/resilience-sim';
const ACTOR = 370834923;
const PREFIX = '[SEC-004 ATTEMPT] ';
const MARKER = '<!-- sec004-attempt-ledger:v1 -->';

export function attemptTitle(record) {
  validateAttemptRecord(record);
  return PREFIX + record.attemptId;
}

export function encodeAttemptRecord(record) {
  validateAttemptRecord(record);

  return MARKER + '\n' + JSON.stringify(record);
}

export function decodeAttemptRecord(body) {
  assert.equal(typeof body, 'string');
  assert.ok(body.startsWith(MARKER + '\n'));

  const record = JSON.parse(
    body.slice(MARKER.length + 1)
  );

  validateAttemptRecord(record);

  return record;
}

function verifyEntry(entry, {issue = false} = {}) {
  validateAttemptAuthor(entry, ACTOR);

  assert.equal(
    entry.user.login,
    'resilience-sim-security-automation[bot]'
  );

  assert.ok(Number.isFinite(Date.parse(entry.created_at)));

  const created = Date.parse(entry.created_at);
  const updated = Date.parse(entry.updated_at);

  assert.ok(Number.isFinite(updated));
  assert.ok(updated >= created);

  if (!issue || entry.comments === 0) {
    assert.equal(
      entry.created_at,
      entry.updated_at,
      'Edited ledger entry requires review'
    );
  }
}

export function createAttemptLedger({
  adapter,
  writesEnabled = false,
  migration = null
}) {
  const migrationPolicy = migration === null
    ? null
    : validateMigrationCheckpoint(migration);
  for (const method of [
    'listIssues',
    'getIssue',
    'listComments',
    'createIssue',
    'verifyContext'
  ]) {
    assert.equal(typeof adapter[method], 'function');
  }

  async function readHistory() {
    const issues = await adapter.listIssues();

    assert.ok(Array.isArray(issues));

    const records = [];
    const seen = new Set();

    for (const issue of issues) {
      if (issue.pull_request) continue;

      const relevant =
        issue.title?.startsWith(PREFIX) ||
        issue.body?.includes(MARKER);

      if (!relevant) continue;

      verifyEntry(issue, {issue: true});

      const confirmed = await adapter.getIssue(issue.number);

      for (const field of [
        'number',
        'title',
        'body',
        'state',
        'comments',
        'created_at',
        'updated_at'
      ]) {
        assert.equal(
          confirmed[field],
          issue[field],
          'Ledger issue changed during retrieval'
        );
      }

      verifyEntry(confirmed, {issue: true});

      assert.equal(issue.state, 'open');

      const initial = decodeAttemptRecord(issue.body);

      assert.equal(initial.status, 'IN_PROGRESS');
      assert.equal(issue.title, attemptTitle(initial));

      assert.ok(!seen.has(initial.attemptId));
      seen.add(initial.attemptId);

      let current = initial;

      const comments = await adapter.listComments(
        issue.number
      );

      assert.ok(Array.isArray(comments));
      assert.equal(comments.length, issue.comments);

      const commentIds = new Set();
      let previousTimestamp = Date.parse(issue.created_at);

      for (const comment of comments) {
        assert.ok(!commentIds.has(comment.id));
        commentIds.add(comment.id);

        // Unrecognized comments cannot change state.
        if (!comment.body?.startsWith(MARKER)) {
          continue;
        }

        verifyEntry(comment);

        const timestamp = Date.parse(comment.created_at);

        assert.ok(
          timestamp >= previousTimestamp,
          'Ledger comment chronology invalid'
        );

        previousTimestamp = timestamp;

        const next = decodeAttemptRecord(comment.body);

        validateAttemptTransition(current, next);

        current = next;
      }

      records.push({
        ...current,
        issueNumber: issue.number
      });
    }

    return {
      records,
      recordValidation: 'PASS',

      // Issue enumeration alone cannot prove that
      // historical records have not been deleted.
      historyVerified: false,
      executionAuthorized: false
    };
  }

  async function planRegistration(record) {
    validateAttemptRecord(record);
    assert.equal(record.status, 'IN_PROGRESS');

    const history = await readHistory();

    const retry = evaluateRemediationRetry({
      schema_version: 1,
      fingerprint: record.fingerprint,
      historyVerified: history.historyVerified,
      attempts: history.records
    });

    return {
      record,
      retry,
      migrationAccepted: migrationPolicy !== null,
      migrationPolicy,
      writesEnabled,
      registrationAuthorized: false,
      executionAuthorized: false,
      publicationAuthorized: false,
      deploymentAuthorized: false
    };
  }

  async function registerAttempt(record) {
    const plan = await planRegistration(record);

    assert.equal(writesEnabled, true);
    assert.equal(
      plan.registrationAuthorized,
      true,
      'Verified history and activation required'
    );

    // Intentionally unreachable until the protected
    // history-verification boundary is integrated.
    await adapter.verifyContext();

    return adapter.createIssue({
      title: attemptTitle(record),
      body: encodeAttemptRecord(record)
    });
  }

  return {
    readHistory,
    planRegistration,
    registerAttempt
  };
}

export async function withAttemptCredentials(
  operation,
  {
    authenticate = createInstallationToken,
    revoke = revokeInstallationToken
  } = {}
) {
  assert.equal(typeof operation, 'function');

  const credentials = await authenticate(
    'attempt-registration'
  );

  try {
    assert.equal(credentials.repository, REPO);
    assert.equal(credentials.installationId, 194606053);
    assert.equal(credentials.profile, 'attempt-registration');

    assert.deepEqual(credentials.permissions, {
      issues: 'write',
      metadata: 'read'
    });

    return await operation(credentials.token);
  } finally {
    await revoke(credentials.token);
  }
}

export function createGitHubAttemptAdapter({
  token,
  verifyContext,
  fetchImpl = fetch,
  wait = ms => new Promise(resolve => setTimeout(resolve, ms))
}) {
  assert.equal(typeof token, 'string');
  assert.ok(token.length > 0);
  assert.equal(typeof verifyContext, 'function');
  assert.equal(typeof fetchImpl, 'function');

  const origin = 'https://api.github.com';
  const base = `/repos/${REPO}/issues`;

  async function read(endpoint) {
    const url = new URL(endpoint, origin);

    assert.equal(url.origin, origin);
    assert.ok(
      url.pathname === base ||
      url.pathname.startsWith(base + '/')
    );

    for (let attempt = 1; attempt <= 3; attempt++) {
      let response;

      try {
        response = await fetchImpl(url.toString(), {
          method: 'GET',
          redirect: 'error',
          headers: {
            Authorization: `Bearer ${token}`,
            Accept: 'application/vnd.github+json',
            'X-GitHub-Api-Version': '2022-11-28'
          },
          signal: AbortSignal.timeout(30000)
        });
      } catch {
        if (attempt === 3) {
          throw new Error('GitHub ledger transport failure');
        }

        await wait(1000 * attempt);
        continue;
      }

      if (response.ok) {
        return {
          data: await response.json(),
          link: response.headers.get('link')
        };
      }

      if (
        [429, 500, 502, 503, 504].includes(response.status) &&
        attempt < 3
      ) {
        await wait(1000 * attempt);
        continue;
      }

      throw new Error(
        `GitHub ledger read failed: HTTP ${response.status}`
      );
    }

    throw new Error('GitHub ledger retry limit exceeded');
  }

  async function paginate(endpoint) {
    const results = [];
    const visited = new Set();
    const expectedPath = new URL(endpoint, origin).pathname;

    let next = new URL(endpoint, origin).toString();

    while (next !== null) {
      assert.ok(visited.size < 100, 'Pagination limit exceeded');
      assert.ok(!visited.has(next), 'Pagination cycle detected');

      const url = new URL(next);

      assert.equal(url.origin, origin);
      assert.equal(url.pathname, expectedPath);

      visited.add(next);

      const response = await read(next);

      assert.ok(Array.isArray(response.data));
      results.push(...response.data);

      const matches = [
        ...(response.link || '').matchAll(
          /<([^>]+)>;\s*rel="next"/g
        )
      ];

      assert.ok(matches.length <= 1);

      next = matches.length === 1
        ? matches[0][1]
        : null;
    }

    return results;
  }

  function validateNumber(number) {
    assert.ok(Number.isSafeInteger(number));
    assert.ok(number > 0);
  }

  return {
    verifyContext,

    async listIssues() {
      return paginate(
        `${base}?state=all&per_page=100`
      );
    },

    async getIssue(number) {
      validateNumber(number);

      const result = await read(`${base}/${number}`);

      assert.equal(result.data.number, number);
      assert.ok(!result.data.pull_request);

      return result.data;
    },

    async listComments(number) {
      validateNumber(number);

      return paginate(
        `${base}/${number}/comments?per_page=100`
      );
    },

    async createIssue() {
      throw new Error(
        'Live attempt registration remains disabled'
      );
    }
  };
}

export async function inspectLiveAttemptLedger() {
  return withAttemptCredentials(async token => {
    const adapter = createGitHubAttemptAdapter({
      token,
      async verifyContext() {
        throw new Error('Write context is not authorized');
      }
    });

    const ledger = createAttemptLedger({adapter});

    return ledger.readHistory();
  });
}

export function validateMigrationCheckpoint(checkpoint) {
  assert.equal(checkpoint.schema_version, 1);
  assert.equal(checkpoint.repository, REPO);
  assert.equal(checkpoint.workflow_id, 459631248);
  assert.equal(checkpoint.installation_id, 194606053);
  assert.equal(checkpoint.automation_actor_id, ACTOR);

  assert.equal(
    checkpoint.status,
    'ACCEPTED_FOR_CONTROLLED_TESTING'
  );

  assert.equal(
    checkpoint.owner_acceptance.scope,
    'IMPLEMENTATION_AND_CONTROLLED_TESTING'
  );

  assert.equal(
    checkpoint.owner_acceptance.migration_approach_accepted,
    true
  );

  assert.equal(
    checkpoint.owner_acceptance.retry_policy_accepted,
    true
  );

  assert.equal(
    checkpoint.owner_acceptance.live_activation_authorized,
    false
  );

  assert.equal(
    checkpoint.owner_acceptance
      .historical_completeness_accepted_as_verified,
    false
  );

  const policy = checkpoint.retry_policy;

  assert.equal(
    policy.maximum_attempts_per_material_fingerprint,
    2
  );

  assert.equal(policy.maximum_automatic_retries, 1);

  assert.deepEqual(policy.retryable_failure_classes, [
    'TRANSIENT_INFRASTRUCTURE'
  ]);

  assert.equal(policy.missing_evidence_requires_review, true);
  assert.equal(
    policy.existing_pr_prevents_duplicate_attempt,
    true
  );
  assert.equal(policy.human_merge_approval_required, true);

  const historical = checkpoint.historical_workflow_runs;

  assert.ok(Array.isArray(historical));
  assert.equal(historical.length, 34);

  const ids = new Set();

  for (const run of historical) {
    assert.ok(Number.isSafeInteger(run.id));
    assert.ok(run.id > 0);
    assert.ok(!ids.has(run.id));

    ids.add(run.id);

    assert.match(run.head_sha, /^[a-f0-9]{40}$/);
  }

  assert.ok(ids.has(52984763344));
  assert.ok(ids.has(52986857676));

  assert.equal(checkpoint.historical_ledger_count, 0);

  for (const key of [
    'workflow_history_sha256',
    'issue_inventory_sha256',
    'reconciliation_sha256'
  ]) {
    assert.match(
      checkpoint.evidence[key],
      /^sha256:[a-f0-9]{64}$/
    );
  }

  for (const key of [
    'activation_authorized',
    'registration_authorized',
    'rebuild_authorized',
    'publication_authorized',
    'deployment_authorized',
    'issue_closure_authorized'
  ]) {
    assert.equal(checkpoint.controls[key], false);
  }

  assert.equal(
    checkpoint.controls.historical_completeness_verified,
    false
  );

  assert.equal(
    checkpoint.controls.historical_runs_are_registered_attempts,
    false
  );

  return {
    migrationAccepted: true,
    historicalRunCount: historical.length,
    maximumAttempts: 2,
    maximumAutomaticRetries: 1,
    historyVerified: false,
    registrationAuthorized: false,
    executionAuthorized: false
  };
}

export function readMigrationCheckpoint(
  file = 'config/security/sec004-attempt-migration.json'
) {
  const checkpoint = JSON.parse(
    fs.readFileSync(file, 'utf8')
  );

  validateMigrationCheckpoint(checkpoint);

  return checkpoint;
}
