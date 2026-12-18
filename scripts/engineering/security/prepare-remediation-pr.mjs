import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFileSync } from 'node:child_process';

import {
  patchHash,
  validatePatch
} from './validate-remediation-patch.mjs';

function git(root, args) {
  return execFileSync('git', args, {
    cwd: root,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe']
  });
}

export function expectedContent(original, changes) {
  let content = original;

  for (const change of changes) {
    const immutable =
      /^[a-z0-9][a-z0-9./:_-]*@sha256:[a-f0-9]{64}$/;

    assert.match(change.current, immutable);
    assert.match(change.proposed, immutable);

    assert.notEqual(change.current, change.proposed);

    assert.equal(
      change.current.split('@')[0],
      change.proposed.split('@')[0],
      'Image name or tag changed'
    );

    const occurrences =
      content.split(change.current).length - 1;

    assert.equal(
      occurrences,
      1,
      'Expected exactly one approved reference'
    );

    content = content.replace(
      change.current,
      change.proposed
    );
  }

  return content;
}

export function prepareRemediation({
  root,
  sourceCommit,
  patch,
  expectedHash,
  proposals
}) {
  assert.match(sourceCommit, /^[a-f0-9]{40}$/);

  assert.equal(
    git(root, ['rev-parse', 'HEAD']).trim(),
    sourceCommit,
    'Source commit mismatch'
  );

  assert.equal(
    patchHash(patch),
    expectedHash,
    'Patch integrity mismatch'
  );

  const temporary = fs.mkdtempSync(
    path.join(os.tmpdir(), 'sec004-pr-')
  );

  const worktree = path.join(temporary, 'worktree');
  const patchFile = path.join(temporary, 'candidate.patch');

  let added = false;

  try {
    fs.writeFileSync(patchFile, patch);

    git(root, [
      'worktree', 'add', '--detach',
      worktree, sourceCommit
    ]);

    added = true;

    git(worktree, [
      'apply', '--check', '--index', patchFile
    ]);

    git(worktree, [
      'apply', '--index', patchFile
    ]);

    const changedFiles = git(worktree, [
      'diff', '--cached', '--name-only', '-z'
    ]).split('\0').filter(Boolean);

    const validation = validatePatch({
      patch,
      expectedHash,
      proposals,
      changedFiles
    });

    const changesByFile = new Map();

    for (const proposal of proposals.proposals) {
      for (const change of proposal.changes) {
        const changes =
          changesByFile.get(change.path) || [];

        changes.push(change);
        changesByFile.set(change.path, changes);
      }
    }

    for (const file of changedFiles) {
      const original = git(worktree, [
        'show', `${sourceCommit}:${file}`
      ]);

      const expected = expectedContent(
        original,
        changesByFile.get(file)
      );

      const actual = fs.readFileSync(
        path.join(worktree, file),
        'utf8'
      );

      assert.equal(
        actual,
        expected,
        `Unexpected content modification: ${file}`
      );
    }

    git(worktree, ['diff', '--cached', '--check']);

    assert.equal(
      git(worktree, ['diff', '--name-only']).trim(),
      '',
      'Unexpected unstaged modifications'
    );

    assert.equal(
      git(worktree, [
        'ls-files', '--others', '--exclude-standard'
      ]).trim(),
      '',
      'Unexpected untracked files'
    );

    const tree = git(worktree, ['write-tree']).trim();

    return {
      schema_version: 1,
      sourceCommit,
      patchSha256: expectedHash,
      candidateTree: tree,
      files: validation.files,
      branch:
        `automation/sec004-remediation-${expectedHash.slice(0, 16)}`,
      validation: 'PASS',
      humanApprovalRequired: true,
      prCreationAuthorized: false,
      mergeAuthorized: false,
      publicationAuthorized: false,
      deploymentAuthorized: false,
      issueClosureAuthorized: false
    };

  } finally {
    if (added) {
      git(root, [
        'worktree', 'remove', '--force', worktree
      ]);
    }

    fs.rmSync(temporary, {
      recursive: true,
      force: true
    });
  }
}
