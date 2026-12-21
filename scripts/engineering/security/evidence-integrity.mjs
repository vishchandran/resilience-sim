import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';

const REQUIRED = [
  'execution-completion.json',
  'remediation-eligibility.json',
  'eligibility-evidence.json',
  'lifecycle-comparison.json',
  'database-snapshot.json',
  'remediation-proposals.json',
  'published/inventory.json',
  'regression/postgresql-baseline.json',
  'regression/postgresql-candidate.json',
  'regression/baseline-functional.log',
  'regression/candidate-functional.log',
  ...[
    'reference-service',
    'python-runtime',
    'validation-probe'
  ].flatMap(image => [
    `published/${image}.json`,
    `regression/${image}-baseline.json`,
    `regression/${image}-candidate.json`
  ])
];

function hash(value) {
  return crypto.createHash('sha256')
    .update(value)
    .digest('hex');
}

function git(args) {
  return execFileSync('git', args, {
    encoding: 'utf8'
  }).trim();
}

function read(file) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

function digest(file) {
  assert.ok(fs.lstatSync(file).isFile());
  return hash(fs.readFileSync(file));
}

export function evidenceHashes(directory) {
  const files = [...REQUIRED];

  if (fs.existsSync(
    path.join(directory, 'candidate.patch')
  )) {
    files.push('candidate.patch');
  }

  return Object.fromEntries(
    files.sort().map(file => [
      file,
      digest(path.join(directory, file))
    ])
  );
}

export function verifyHashes(expected, actual) {
  assert.deepEqual(
    actual,
    expected,
    'Execution evidence changed or is incomplete'
  );

  return true;
}

function sourceIdentity() {
  assert.equal(
    git(['status', '--porcelain']),
    '',
    'Source tree must be clean'
  );

  return {
    commit: git(['rev-parse', 'HEAD']),
    releaseInventory: git([
      'rev-parse', 'HEAD:config/releases'
    ]),
    securityConfiguration: git([
      'rev-parse', 'HEAD:config/security'
    ])
  };
}

function validateCompletion(directory) {
  const completion = read(path.join(
    directory, 'execution-completion.json'
  ));

  const eligibility = read(path.join(
    directory, 'remediation-eligibility.json'
  ));

  assert.equal(completion.execution, 'PASS');
  assert.equal(completion.executionCleanup, 'PASS');
  assert.equal(completion.decision, eligibility.decision);
  assert.equal(completion.writeAuthorized, false);
  assert.equal(completion.publicationAuthorized, false);
  assert.equal(completion.issueClosureAuthorized, false);

  assert.notEqual(
    eligibility.decision,
    'VALIDATION_FAILED'
  );
}

export function validateSource(expected, actual) {
  assert.deepEqual(
    actual,
    expected,
    'Source commit or approved configuration changed'
  );

  return true;
}

export function validateAge(timestamp, now = Date.now()) {
  const age = now - Date.parse(timestamp);

  assert.ok(Number.isFinite(age));
  assert.ok(age >= -300000);
  assert.ok(age <= 3600000, 'Evidence expired');

  return true;
}

function seal(directory, start) {
  validateCompletion(directory);

  validateSource(start.source, sourceIdentity());

  const completion = read(path.join(
    directory, 'execution-completion.json'
  ));

  validateAge(completion.completed_at);

  assert.ok(
    Date.parse(completion.completed_at) >=
    Date.parse(start.started_at)
  );

  const manifest = {
    schema_version: 1,
    source: start.source,
    started_at: start.started_at,
    completed_at: completion.completed_at,
    evidence: evidenceHashes(directory),
    publicationAuthorized: false,
    issueClosureAuthorized: false
  };

  fs.writeFileSync(
    path.join(directory, 'evidence-integrity.json'),
    JSON.stringify(manifest, null, 2) + '\n',
    { flag: 'wx' }
  );

  return manifest;
}

function verify(directory) {
  validateCompletion(directory);

  const manifest = read(path.join(
    directory, 'evidence-integrity.json'
  ));

  assert.equal(manifest.schema_version, 1);
  assert.equal(manifest.publicationAuthorized, false);
  assert.equal(manifest.issueClosureAuthorized, false);

  const completion = read(path.join(
    directory, 'execution-completion.json'
  ));

  const eligibility = read(path.join(
    directory, 'remediation-eligibility.json'
  ));

  assert.equal(
    manifest.completed_at,
    completion.completed_at
  );

  assert.ok(
    Date.parse(manifest.started_at) <=
    Date.parse(manifest.completed_at)
  );

  if (eligibility.prAuthorized === true) {
    assert.ok(
      manifest.evidence['candidate.patch'],
      'Eligible remediation requires a sealed patch'
    );

    assert.ok(
      fs.statSync(
        path.join(directory, 'candidate.patch')
      ).size > 0,
      'Eligible remediation requires a non-empty patch'
    );
  }

  validateAge(manifest.completed_at);
  validateSource(manifest.source, sourceIdentity());

  verifyHashes(
    manifest.evidence,
    evidenceHashes(directory)
  );

  return manifest;
}

if (
  process.argv[1] &&
  path.resolve(process.argv[1]) ===
    new URL(import.meta.url).pathname
) {
  const command = process.argv[2];

  if (command === 'start') {
    console.log(JSON.stringify({
      schema_version: 1,
      started_at: new Date().toISOString(),
      source: sourceIdentity()
    }, null, 2));

  } else if (command === 'seal') {
    const directory = process.argv[3];
    const start = read(process.argv[4]);

    console.log(JSON.stringify(
      seal(directory, start), null, 2
    ));

  } else if (command === 'verify') {
    console.log(JSON.stringify(
      verify(process.argv[3]), null, 2
    ));

  } else {
    throw new Error('Unsupported evidence command');
  }
}
