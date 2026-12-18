import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

import {
  createInstallationToken,
  revokeInstallationToken
} from './github-app-auth.mjs';

const REPO = 'vishchandran/resilience-sim';

export function validateContext(env) {
  assert.equal(env.GITHUB_ACTIONS, 'true');
  assert.equal(env.GITHUB_REPOSITORY, REPO);
  assert.equal(env.GITHUB_REF, 'refs/heads/main');

  assert.equal(
    env.GITHUB_WORKFLOW_REF,
    `${REPO}/.github/workflows/patch-remediation.yml@refs/heads/main`
  );

  assert.match(env.GITHUB_SHA, /^[a-f0-9]{40}$/);

  assert.ok([
    'schedule',
    'workflow_dispatch',
    'workflow_run'
  ].includes(env.GITHUB_EVENT_NAME));

  return true;
}

export function executionEnvironment(env, token) {
  assert.ok(typeof token === 'string' && token.length > 0);

  const child = {};

  for (const key of [
    'PATH',
    'HOME',
    'LANG',
    'LC_ALL',
    'TMPDIR',
    'GITHUB_ACTIONS',
    'GITHUB_REPOSITORY',
    'GITHUB_REF',
    'GITHUB_WORKFLOW_REF',
    'GITHUB_SHA',
    'GITHUB_EVENT_NAME'
  ]) {
    if (env[key] !== undefined) {
      child[key] = env[key];
    }
  }

  if (env.SEC004_REGISTRATION_ENABLED === 'true') {
    child.SEC004_REGISTRATION_ENABLED = 'true';
  }

  if (env.SEC004_REMEDIATION_ENABLED === 'true') {
    child.SEC004_REMEDIATION_ENABLED = 'true';
  }

  child.GH_TOKEN = token;
  child.GH_PROMPT_DISABLED = '1';
  child.GIT_TERMINAL_PROMPT = '0';

  return child;
}

export async function executeWithToken({
  run,
  mode,
  env,
  authenticate,
  revoke,
  verify,
  execute
}) {
  validateContext(env);

  assert.ok([
    '--dry-run',
    '--apply-controlled'
  ].includes(mode));

  await verify(run);

  const credentials = await authenticate();

  try {
    assert.equal(credentials.repository, REPO);

    const childEnv = executionEnvironment(
      env,
      credentials.token
    );

    await execute(run, mode, childEnv);

    return {
      schema_version: 1,
      repository: REPO,
      sourceCommit: env.GITHUB_SHA,
      mode,
      execution: 'PASS',
      installationId: credentials.installationId,
      mergeAuthorized: false,
      publicationAuthorized: false,
      deploymentAuthorized: false,
      issueClosureAuthorized: false
    };

  } finally {
    await revoke(credentials.token);
  }
}

async function main() {
  const run = path.resolve(process.argv[2] || '');
  const mode = process.argv[3] || '--dry-run';

  const report = path.join(
    run,
    'github',
    'controlled-execution-result.json'
  );

  fs.mkdirSync(path.dirname(report), {
    recursive: true
  });

  fs.rmSync(report, { force: true });

  const credentialReport = path.join(
    run,
    'github',
    'credential-lifecycle.json'
  );

  fs.rmSync(credentialReport, { force: true });

  function recordCredentialLifecycle(state) {
    fs.writeFileSync(
      credentialReport,
      JSON.stringify({
        schema_version: 1,
        repository: REPO,
        sourceCommit: process.env.GITHUB_SHA,
        ...state,
        recorded_at: new Date().toISOString()
      }, null, 2) + '\\n'
    );
  }

  const result = await executeWithToken({
    run,
    mode,
    env: process.env,
    authenticate: createInstallationToken,
    async revoke(token) {
      try {
        await revokeInstallationToken(token);
      } catch {
        recordCredentialLifecycle({
          tokenRevocation: 'FAIL'
        });

        console.error(
          'FAIL: Installation token revocation'
        );

        throw new Error(
          'Installation token revocation failed'
        );
      }

      recordCredentialLifecycle({
        tokenRevocation: 'PASS'
      });

      console.log(
        'PASS: Installation token revoked'
      );
    },

    verify(directory) {
      const env = executionEnvironment(
        process.env,
        process.env.GH_TOKEN || 'verification-only'
      );

      delete env.GH_TOKEN;

      execFileSync('node', [
        'scripts/engineering/security/evidence-integrity.mjs',
        'verify',
        directory
      ], {
        env,
        stdio: 'inherit'
      });
    },

    execute(directory, executionMode, env) {
      execFileSync('node', [
        'scripts/engineering/security/sync-github-issues.mjs',
        directory,
        executionMode
      ], {
        env,
        stdio: 'inherit',
        timeout: 480000
      });
    }
  });

  result.tokenRevocation = 'PASS';

  fs.writeFileSync(
    report,
    JSON.stringify(result, null, 2) + '\n'
  );

  console.log('PASS: Controlled execution completed');
  console.log('PASS: Installation token revoked');
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(
    path.resolve(process.argv[1])
  ).href
) {
  main().catch(() => {
    console.error(
      'FAIL: Controlled execution or credential revocation failed'
    );
    process.exitCode = 1;
  });
}
