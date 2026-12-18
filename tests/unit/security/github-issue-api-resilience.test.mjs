import assert from 'node:assert/strict';
import test from 'node:test';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

import {
  createLiveIssueAdapter
} from '../../../scripts/engineering/security/github-issue-adapter.mjs';

async function scenario(responses, operation, verify) {
  const directory = fs.mkdtempSync(
    path.join(os.tmpdir(), 'sec004-api-')
  );

  const previous = {
    PATH: process.env.PATH,
    GH_TOKEN: process.env.GH_TOKEN,
    SEC004_APP_PRIVATE_KEY:
      process.env.SEC004_APP_PRIVATE_KEY,
    SEC004_TEST_DIRECTORY:
      process.env.SEC004_TEST_DIRECTORY
  };

  try {
    fs.writeFileSync(
      path.join(directory, 'responses.json'),
      JSON.stringify(responses)
    );

    fs.writeFileSync(
      path.join(directory, 'count'),
      '0'
    );

    fs.writeFileSync(
      path.join(directory, 'gh'),
      `#!/usr/bin/env node
const fs = require('node:fs');
const path = require('node:path');
const root = process.env.SEC004_TEST_DIRECTORY;
const counter = path.join(root, 'count');
const count = Number(fs.readFileSync(counter, 'utf8'));
fs.writeFileSync(counter, String(count + 1));
const responses = JSON.parse(
  fs.readFileSync(path.join(root, 'responses.json'), 'utf8')
);
const response = responses[count];
if (!response) process.exit(99);
if (response.error) {
  process.stderr.write(response.error);
  process.exit(1);
}
process.stdout.write(response.output);
`,
      { mode: 0o700 }
    );

    process.env.PATH =
      directory + path.delimiter + previous.PATH;

    process.env.GH_TOKEN = 'synthetic-test-token';
    process.env.SEC004_TEST_DIRECTORY = directory;
    delete process.env.SEC004_APP_PRIVATE_KEY;

    const adapter = createLiveIssueAdapter({
      output: directory,
      writesEnabled: true,
      verifyContext() {}
    });

    const count = () => Number(
      fs.readFileSync(
        path.join(directory, 'count'), 'utf8'
      )
    );

    await verify(() => operation(adapter), count);

  } finally {
    for (const [key, value] of Object.entries(previous)) {
      if (value === undefined) {
        delete process.env[key];
      } else {
        process.env[key] = value;
      }
    }

    fs.rmSync(directory, {
      recursive: true,
      force: true
    });
  }
}

const success = { output: '[[]]' };
const unavailable = { error: 'gh: HTTP 503' };
const list = adapter => adapter.listIssues();

test('Successful read uses one request', async () => {
  await scenario([success], list, async (run, count) => {
    assert.deepEqual(await run(), []);
    assert.equal(count(), 1);
  });
});

test('HTTP 503 read recovers on retry', async () => {
  await scenario(
    [unavailable, success], list,
    async (run, count) => {
      assert.deepEqual(await run(), []);
      assert.equal(count(), 2);
    }
  );
});

test('Persistent HTTP 503 stops after three attempts', async () => {
  await scenario(
    [unavailable, unavailable, unavailable], list,
    async (run, count) => {
      await assert.rejects(run, /HTTP 503; attempt 3\/3/);
      assert.equal(count(), 3);
    }
  );
});

test('HTTP 401 is not retried', async () => {
  await scenario(
    [{ error: 'gh: HTTP 401' }], list,
    async (run, count) => {
      await assert.rejects(run, /HTTP 401/);
      assert.equal(count(), 1);
    }
  );
});

test('HTTP 403 is not retried', async () => {
  await scenario(
    [{ error: 'gh: HTTP 403' }], list,
    async (run, count) => {
      await assert.rejects(run, /HTTP 403/);
      assert.equal(count(), 1);
    }
  );
});

test('Malformed JSON is rejected without retry', async () => {
  await scenario(
    [{ output: 'invalid JSON' }], list,
    async (run, count) => {
      await assert.rejects(run, /invalid JSON/);
      assert.equal(count(), 1);
    }
  );
});

test('Issue creation failure is never automatically retried',
  async () => {
    await scenario(
      [unavailable],
      adapter => adapter.createIssue({
        title: 'Synthetic security issue',
        body:
          '<!-- sec004-fingerprint:' +
          'a'.repeat(64) + ' -->\n' +
          '<!-- sec004-registration:pending -->'
      }),
      async (run, count) => {
        await assert.rejects(run, /POST failed: HTTP 503/);
        assert.equal(count(), 1);
      }
    );
  }
);

test('Raw API error details are not exposed', async () => {
  await scenario(
    [{ error: 'HTTP 401 synthetic-sensitive-value' }],
    list,
    async (run, count) => {
      await assert.rejects(run, error => {
        assert.match(error.message, /HTTP 401/);
        assert.ok(
          !error.message.includes('synthetic-sensitive-value')
        );
        return true;
      });

      assert.equal(count(), 1);
    }
  );
});
