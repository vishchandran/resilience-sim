import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const REPO = 'vishchandran/resilience-sim';

export function createIssueAdapter({
  verifyContext,
  request,
  record,
  writesEnabled = false
}) {
  assert.equal(typeof verifyContext, 'function');
  assert.equal(typeof request, 'function');
  assert.equal(typeof record, 'function');

  return {
    verifyContext,

    async listIssues() {
      const pages = await request([
        'api',
        '--paginate',
        '--slurp',
        `repos/${REPO}/issues?state=all&per_page=100`
      ]);

      assert.ok(Array.isArray(pages));
      assert.ok(pages.every(Array.isArray));

      return pages.flat().filter(
        item => !item.pull_request
      );
    },

    async getIssue(number) {
      assert.ok(Number.isInteger(number));
      assert.ok(number > 0);

      const issue = await request([
        'api',
        `repos/${REPO}/issues/${number}`
      ]);

      assert.equal(issue.number, number);
      assert.ok(!issue.pull_request);

      assert.equal(
        issue.html_url,
        `https://github.com/${REPO}/issues/${number}`
      );

      return issue;
    },

    async createIssue({ title, body }) {
      assert.equal(
        writesEnabled,
        true,
        'Issue creation disabled'
      );

      assert.equal(typeof title, 'string');
      assert.ok(title.trim().length > 0);
      assert.ok(title.length <= 256);

      assert.equal(typeof body, 'string');
      assert.ok(body.length <= 65536);

      const markers = [...body.matchAll(
        /<!-- sec004-fingerprint:([a-f0-9]{64}) -->/g
      )];

      assert.equal(markers.length, 1);

      assert.ok(body.startsWith(markers[0][0]));

      assert.ok(body.includes(
        '<!-- sec004-registration:pending -->'
      ));

      await verifyContext();

      const created = await request([
        'api',
        '--method', 'POST',
        `repos/${REPO}/issues`,
        '--input', '-'
      ], {
        title,
        body
      });

      assert.ok(Number.isInteger(created.number));
      assert.ok(created.number > 0);
      assert.equal(created.state, 'open');
      assert.ok(!created.pull_request);

      assert.equal(
        created.html_url,
        `https://github.com/${REPO}/issues/${created.number}`
      );

      return created;
    },

    async recordResult(result) {
      assert.equal(result.schema_version, 1);
      assert.ok(Number.isInteger(result.issue));
      assert.ok(result.issue > 0);

      assert.match(
        result.fingerprint,
        /^[a-f0-9]{64}$/
      );

      assert.equal(
        result.registrationStatus,
        'PENDING_GOVERNANCE_APPROVAL'
      );

      assert.equal(result.publicationAuthorized, false);
      assert.equal(result.issueClosureAuthorized, false);

      await record(result);
    }
  };
}

export function createLiveIssueAdapter({
  verifyContext,
  output,
  writesEnabled = false
}) {
  assert.ok(process.env.GH_TOKEN);
  assert.equal(
    process.env.SEC004_APP_PRIVATE_KEY,
    undefined
  );

  fs.mkdirSync(output, { recursive: true });

  return createIssueAdapter({
    verifyContext,
    writesEnabled,

    async request(args, payload) {
      const options = {
        encoding: 'utf8',
        timeout: 120000,
        maxBuffer: 20 * 1024 * 1024,
        stdio: ['pipe', 'pipe', 'pipe']
      };

      if (payload !== undefined) {
        options.input = JSON.stringify(payload);
      }

      const methodIndex = args.indexOf('--method');
      const method = methodIndex >= 0
        ? args[methodIndex + 1]
        : 'GET';

      const readOnly =
        method === 'GET' && payload === undefined;

      const maxAttempts = readOnly ? 3 : 1;

      for (
        let attempt = 1;
        attempt <= maxAttempts;
        attempt++
      ) {
        let response;

        try {
          response = execFileSync('gh', args, options);
        } catch (error) {
          const stderr = String(error.stderr || '');

          const match = stderr.match(
            /HTTP\s+([1-5][0-9]{2})/i
          );

          const status = match
            ? Number(match[1])
            : null;

          const transient =
            [429, 500, 502, 503, 504].includes(status) ||
            error.code === 'ETIMEDOUT' ||
            /connection reset|temporary failure|i\/o timeout|TLS handshake timeout|unexpected EOF/i
              .test(stderr);

          const category = status
            ? `HTTP ${status}`
            : error.code === 'ETIMEDOUT'
              ? 'TIMEOUT'
              : transient
                ? 'TRANSIENT_TRANSPORT_FAILURE'
                : 'CLI_FAILURE';

          if (readOnly && transient &&
              attempt < maxAttempts) {
            console.warn(
              `GitHub issue API read: ${category}; ` +
              `retry ${attempt}/${maxAttempts - 1}`
            );

            await new Promise(resolve =>
              setTimeout(resolve, 2000 * attempt)
            );

            continue;
          }

          throw new Error(
            `GitHub issue API ${method} failed: ` +
            `${category}; attempt ${attempt}/${maxAttempts}`
          );
        }

        try {
          return JSON.parse(response);
        } catch {
          throw new Error(
            'GitHub issue API returned invalid JSON'
          );
        }
      }

      throw new Error(
        'GitHub issue API retry limit exceeded'
      );
    },

    record(result) {
      const file = path.join(
        output,
        'issue-registration-journal.jsonl'
      );

      const descriptor = fs.openSync(
        file,
        'a',
        0o600
      );

      try {
        fs.writeFileSync(
          descriptor,
          JSON.stringify(result) + '\n'
        );

        fs.fsyncSync(descriptor);
      } finally {
        fs.closeSync(descriptor);
      }
    }
  });
}
