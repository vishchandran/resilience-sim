import test from 'node:test';
import assert from 'node:assert/strict';

import {
  validateContext,
  executionEnvironment,
  executeWithToken
} from '../../../scripts/engineering/security/execute-controlled-remediation.mjs';

const repo = 'vishchandran/resilience-sim';

const env = {
  GITHUB_ACTIONS: 'true',
  GITHUB_REPOSITORY: repo,
  GITHUB_REF: 'refs/heads/main',
  GITHUB_WORKFLOW_REF:
    `${repo}/.github/workflows/patch-remediation.yml@refs/heads/main`,
  GITHUB_SHA: 'a'.repeat(40),
  GITHUB_EVENT_NAME: 'schedule',
  SEC004_APP_PRIVATE_KEY: 'synthetic-private-key',
  SEC004_APP_ID: '12345',
  GH_TOKEN: 'original-token',
  GITHUB_TOKEN: 'original-github-token',
  UNRELATED_SECRET: 'synthetic-secret',
  PATH: '/usr/bin'
};

function fixture() {
  const calls = [];

  return {
    calls,
    options: {
      run: '/synthetic/evidence',
      mode: '--dry-run',
      env: { ...env },

      async verify() {
        calls.push('verify');
      },

      async authenticate() {
        calls.push('authenticate');

        return {
          repository: repo,
          token: 'synthetic-installation-token',
          installationId: 123
        };
      },

      async execute(run, mode, childEnv) {
        calls.push('execute');

        assert.equal(
          childEnv.GH_TOKEN,
          'synthetic-installation-token'
        );

        assert.equal(
          childEnv.SEC004_APP_PRIVATE_KEY,
          undefined
        );
      },

      async revoke(token) {
        calls.push('revoke');

        assert.equal(
          token,
          'synthetic-installation-token'
        );
      }
    }
  };
}

test('Trusted main execution context accepted', () => {
  assert.equal(validateContext(env), true);
});

test('Feature branch execution rejected', () => {
  assert.throws(() => validateContext({
    ...env,
    GITHUB_REF: 'refs/heads/feature'
  }));
});

test('PR-triggered execution rejected', () => {
  assert.throws(() => validateContext({
    ...env,
    GITHUB_EVENT_NAME: 'pull_request'
  }));
});

test('Untrusted repository rejected', () => {
  assert.throws(() => validateContext({
    ...env,
    GITHUB_REPOSITORY: 'other/repository'
  }));
});

test('Untrusted workflow rejected', () => {
  assert.throws(() => validateContext({
    ...env,
    GITHUB_WORKFLOW_REF:
      `${repo}/.github/workflows/engineering-ci.yml@refs/heads/main`
  }));
});

test('Child process receives only permitted environment', () => {
  const child = executionEnvironment(env, 'app-token');

  assert.equal(child.GH_TOKEN, 'app-token');
  assert.equal(child.SEC004_APP_PRIVATE_KEY, undefined);
  assert.equal(child.SEC004_APP_ID, undefined);
  assert.equal(child.GITHUB_TOKEN, undefined);
  assert.equal(child.UNRELATED_SECRET, undefined);
});

test('Evidence verified before authentication', async () => {
  const { calls, options } = fixture();

  const result = await executeWithToken(options);

  assert.deepEqual(calls, [
    'verify',
    'authenticate',
    'execute',
    'revoke'
  ]);

  assert.equal(result.execution, 'PASS');
  assert.equal(result.publicationAuthorized, false);
  assert.equal(result.issueClosureAuthorized, false);
  assert.equal(result.mergeAuthorized, false);
  assert.equal(result.deploymentAuthorized, false);
  assert.equal(result.token, undefined);
});

test('Invalid evidence prevents authentication', async () => {
  const { calls, options } = fixture();

  options.verify = async () => {
    calls.push('verify');
    throw new Error('Invalid evidence');
  };

  await assert.rejects(executeWithToken(options));

  assert.deepEqual(calls, ['verify']);
});

test('Token revoked after execution failure', async () => {
  const { calls, options } = fixture();

  options.execute = async () => {
    calls.push('execute');
    throw new Error('Execution failed');
  };

  await assert.rejects(executeWithToken(options));

  assert.deepEqual(calls, [
    'verify',
    'authenticate',
    'execute',
    'revoke'
  ]);
});

test('Revocation failure prevents successful completion', async () => {
  const { options } = fixture();

  options.revoke = async () => {
    throw new Error('Revocation failed');
  };

  await assert.rejects(executeWithToken(options));
});

test('Unsupported execution mode rejected', async () => {
  const { calls, options } = fixture();

  options.mode = '--publish';

  await assert.rejects(executeWithToken(options));
  assert.deepEqual(calls, []);
});

test('Incorrect installation repository rejected and revoked', async () => {
  const { calls, options } = fixture();

  options.authenticate = async () => {
    calls.push('authenticate');

    return {
      repository: 'other/repository',
      token: 'synthetic-installation-token'
    };
  };

  await assert.rejects(executeWithToken(options));

  assert.deepEqual(calls, [
    'verify',
    'authenticate',
    'revoke'
  ]);
});

test('Registration feature flag disabled by default', () => {
  const child = executionEnvironment(env, 'app-token');

  assert.equal(
    child.SEC004_REGISTRATION_ENABLED,
    undefined
  );
});

test('Explicit registration feature flag forwarded', () => {
  const child = executionEnvironment({
    ...env,
    SEC004_REGISTRATION_ENABLED: 'true'
  }, 'app-token');

  assert.equal(
    child.SEC004_REGISTRATION_ENABLED,
    'true'
  );

  assert.equal(
    child.SEC004_APP_PRIVATE_KEY,
    undefined
  );
});

test('Invalid registration feature flag not forwarded', () => {
  const child = executionEnvironment({
    ...env,
    SEC004_REGISTRATION_ENABLED: 'yes'
  }, 'app-token');

  assert.equal(
    child.SEC004_REGISTRATION_ENABLED,
    undefined
  );
});
