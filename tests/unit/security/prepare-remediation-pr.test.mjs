import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

import {
  expectedContent,
  prepareRemediation
} from '../../../scripts/engineering/security/prepare-remediation-pr.mjs';

import {
  patchHash
} from '../../../scripts/engineering/security/validate-remediation-patch.mjs';

const OLD =
  `python:3.12-alpine@sha256:${'a'.repeat(64)}`;

const NEW =
  `python:3.12-alpine@sha256:${'b'.repeat(64)}`;

const FILE = 'infra/build/python/Dockerfile';

const change = {
  path: FILE,
  current: OLD,
  proposed: NEW
};

test('Exact immutable reference replacement', () => {
  assert.equal(
    expectedContent(`FROM ${OLD}\n`, [change]),
    `FROM ${NEW}\n`
  );
});

test('Mutable image reference rejected', () => {
  assert.throws(() =>
    expectedContent(`FROM ${OLD}\n`, [{
      ...change,
      proposed: 'python:latest'
    }])
  );
});

test('Image tag modification rejected', () => {
  assert.throws(() =>
    expectedContent(`FROM ${OLD}\n`, [{
      ...change,
      proposed:
        `python:3.13-alpine@sha256:${'b'.repeat(64)}`
    }])
  );
});

test('Missing original reference rejected', () => {
  assert.throws(() =>
    expectedContent('FROM unrelated\n', [change])
  );
});

test('Ambiguous original reference rejected', () => {
  assert.throws(() =>
    expectedContent(`${OLD}\n${OLD}\n`, [change])
  );
});

function fixture(t, extra = '') {
  const root = fs.mkdtempSync(
    path.join(os.tmpdir(), 'sec004-test-')
  );

  t.after(() =>
    fs.rmSync(root, {
      recursive: true,
      force: true
    })
  );

  function git(args) {
    return execFileSync('git', args, {
      cwd: root,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe']
    });
  }

  git(['init', '-q']);
  git(['config', 'user.name', 'Security Test']);
  git(['config', 'user.email', 'test@example.invalid']);
  git(['config', 'commit.gpgsign', 'false']);

  fs.mkdirSync(path.dirname(path.join(root, FILE)), {
    recursive: true
  });

  fs.writeFileSync(
    path.join(root, FILE),
    `FROM ${OLD}\n`
  );

  git(['add', '.']);
  git(['commit', '-qm', 'Baseline']);

  const sourceCommit =
    git(['rev-parse', 'HEAD']).trim();

  fs.writeFileSync(
    path.join(root, FILE),
    `FROM ${NEW}\n${extra}`
  );

  const patch = git(['diff']);

  git(['restore', FILE]);

  return {
    root,
    sourceCommit,
    patch,
    expectedHash: patchHash(patch),
    proposals: {
      schema_version: 1,
      proposals: [{
        humanApprovalRequired: true,
        publicationAuthorized: false,
        issueClosureAuthorized: false,
        changes: [change]
      }]
    }
  };
}

test('Actual Git patch prepared successfully', t => {
  const result = prepareRemediation(fixture(t));

  assert.equal(result.validation, 'PASS');
  assert.match(result.candidateTree, /^[a-f0-9]{40}$/);
  assert.deepEqual(result.files, [FILE]);
});

test('Unexpected Dockerfile instruction rejected', t => {
  assert.throws(() =>
    prepareRemediation(
      fixture(t, 'RUN echo unexpected\n')
    )
  );
});

test('Incorrect source commit rejected', t => {
  const input = fixture(t);
  input.sourceCommit = 'c'.repeat(40);

  assert.throws(() =>
    prepareRemediation(input)
  );
});

test('Tampered patch rejected', t => {
  const input = fixture(t);
  input.patch += '\n';

  assert.throws(() =>
    prepareRemediation(input)
  );
});

test('Repeated preparation produces identical identity', t => {
  const input = fixture(t);

  const first = prepareRemediation(input);
  const second = prepareRemediation(input);

  assert.equal(first.branch, second.branch);
  assert.equal(first.candidateTree, second.candidateTree);
});

test('Preparation leaves original worktree unchanged', t => {
  const input = fixture(t);

  prepareRemediation(input);

  const status = execFileSync(
    'git', ['status', '--porcelain'], {
      cwd: input.root,
      encoding: 'utf8'
    }
  );

  assert.equal(status, '');
});

test('Preparation does not authorize repository writes', t => {
  const result = prepareRemediation(fixture(t));

  assert.equal(result.prCreationAuthorized, false);
  assert.equal(result.mergeAuthorized, false);
  assert.equal(result.publicationAuthorized, false);
  assert.equal(result.deploymentAuthorized, false);
  assert.equal(result.issueClosureAuthorized, false);
});
