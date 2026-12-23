import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import test from 'node:test';
import { spawnSync } from 'node:child_process';

const root = process.cwd();

function scenario(options = {}) {
  const directory = fs.mkdtempSync(
    path.join(os.tmpdir(), 'external-scanner-test-')
  );

  try {
    const security = path.join(
      directory, 'scripts/engineering/security'
    );

    const validation = path.join(
      directory, 'scripts/engineering/validation'
    );

    const config = path.join(
      directory, 'config/security'
    );

    const bin = path.join(directory, 'bin');
    const database = path.join(directory, 'database');
    const output = path.join(directory, 'evidence');

    for (const folder of [
      security, validation, config, bin, database
    ]) {
      fs.mkdirSync(folder, { recursive: true });
    }

    const scanner = 'scan-external-runtime.sh';

    fs.copyFileSync(
      path.join(root, 'scripts/engineering/security', scanner),
      path.join(security, scanner)
    );

    const reference =
      'otel/opentelemetry-collector@sha256:' +
      'a'.repeat(64);

    fs.writeFileSync(
      path.join(config, 'external-runtime-images.json'),
      JSON.stringify({
        images: [{
          id: 'otel-collector',
          reference
        }]
      })
    );

    fs.writeFileSync(
      path.join(database, 'snapshot.json'),
      '{}'
    );

    fs.writeFileSync(
      path.join(validation, 'external-runtime-images.mjs'),
      'process.exit(0);\n'
    );

    fs.writeFileSync(
      path.join(security, 'verify-scan-db.mjs'),
      'process.exit(0);\n'
    );

    fs.writeFileSync(
      path.join(security, 'evaluate-scan.mjs'),
      `process.exit(${options.evaluationExit ?? 0});\n`
    );

    fs.writeFileSync(
      path.join(
        security,
        'verify-external-image-identity.mjs'
      ),
      `process.exit(${options.identityExit ?? 0});\n`
    );

    fs.writeFileSync(
      path.join(security, 'release-gate.sh'),
      [
        '#!/usr/bin/env bash',
        'printf \'{}\\n\' > "$2"',
        `exit ${options.gateExit ?? 0}`
      ].join('\n') + '\n'
    );

    const identity = JSON.stringify([{
      Os: 'linux',
      Architecture: options.architecture ?? 'arm64',
      RepoDigests: [reference]
    }]);

    fs.writeFileSync(
      path.join(bin, 'docker'),
      [
        '#!/usr/bin/env bash',
        'case "$1" in',
        `  pull) exit ${options.pullExit ?? 0} ;;`,
        `  image) printf '%s\\n' '${identity}' ;;`,
        '  *) exit 99 ;;',
        'esac'
      ].join('\n') + '\n',
      { mode: 0o755 }
    );

    fs.writeFileSync(
      path.join(bin, 'git'),
      '#!/usr/bin/env bash\nprintf "%040d\\n" 0\n',
      { mode: 0o755 }
    );

    const result = spawnSync(
      'bash',
      [path.join(security, scanner), output],
      {
        encoding: 'utf8',
        timeout: 15000,
        env: {
          ...process.env,
          PATH: `${bin}:${process.env.PATH}`,
          SECURITY_SCAN_DB: database
        }
      }
    );

    assert.ifError(result.error);

    const summary = JSON.parse(fs.readFileSync(
      path.join(output, 'monitoring-summary.json'),
      'utf8'
    ));

    const checksums = JSON.parse(fs.readFileSync(
      path.join(output, 'checksums.json'),
      'utf8'
    ));

    const results = fs.readFileSync(
      path.join(output, 'results.tsv'),
      'utf8'
    );

    assert.deepEqual(
      Object.keys(checksums).sort(),
      fs.readdirSync(output)
        .filter(name => name !== 'checksums.json')
        .sort()
    );

    for (const [name, expected] of Object.entries(checksums)) {
      const actual = crypto.createHash('sha256')
        .update(fs.readFileSync(path.join(output, name)))
        .digest('hex');

      assert.equal(actual, expected);
    }

    assert.equal(summary.images_assessed, 1);

    assert.equal(
      summary.policy_passed +
      summary.policy_blocked +
      summary.infrastructure_errors,
      1
    );

    assert.equal(summary.publication_authorized, false);
    assert.equal(summary.deployment_authorized, false);
    assert.equal(summary.automatic_remediation_authorized, false);

    return {
      exit: result.status,
      summary,
      results
    };

  } finally {
    fs.rmSync(directory, {
      recursive: true,
      force: true
    });
  }
}

test('Clean verified image passes monitoring', () => {
  const result = scenario();

  assert.equal(result.exit, 0);
  assert.equal(result.summary.policy_passed, 1);
  assert.match(result.results, /POLICY_PASS/);
});

test('Policy-blocked image retains exit 1', () => {
  const result = scenario({ gateExit: 1 });

  assert.equal(result.exit, 1);
  assert.equal(result.summary.policy_blocked, 1);
  assert.match(result.results, /POLICY_BLOCKED/);
});

test('Scanner infrastructure failure returns exit 2', () => {
  const result = scenario({ gateExit: 2 });

  assert.equal(result.exit, 2);
  assert.equal(result.summary.infrastructure_errors, 1);
});

test('Identity verification failure returns exit 2', () => {
  const result = scenario({ identityExit: 1 });

  assert.equal(result.exit, 2);
  assert.equal(result.summary.infrastructure_errors, 1);
});

test('Identity failure overrides policy-blocked result', () => {
  const result = scenario({
    gateExit: 1,
    identityExit: 1
  });

  assert.equal(result.exit, 2);
  assert.equal(result.summary.policy_blocked, 0);
  assert.equal(result.summary.infrastructure_errors, 1);
});

test('Invalid assessment evidence returns exit 2', () => {
  const result = scenario({ evaluationExit: 1 });

  assert.equal(result.exit, 2);
  assert.equal(result.summary.infrastructure_errors, 1);
});

test('Registry pull failure returns exit 2', () => {
  const result = scenario({ pullExit: 1 });

  assert.equal(result.exit, 2);
  assert.equal(result.summary.infrastructure_errors, 1);
});

test('Incorrect runtime architecture returns exit 2', () => {
  const result = scenario({ architecture: 'amd64' });

  assert.equal(result.exit, 2);
  assert.equal(result.summary.infrastructure_errors, 1);
});
