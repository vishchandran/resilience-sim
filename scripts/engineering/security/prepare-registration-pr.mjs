import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

import {
  planRegistration,
  bindIssueReference
} from './plan-issue-registration.mjs';

import {
  reconcileRegistration
} from './reconcile-registration.mjs';

const GOV = 'docs/00-program-governance';

const FILES = [
  `${GOV}/engineering-issues-register.csv`,
  `${GOV}/engineering-issues-register.md`
].sort();

export function recoverRegistrations({
  issues,
  findings,
  register,
  catalogue,
  associations
}) {
  const reconciliation = reconcileRegistration({
    issues,
    register
  });

  assert.equal(
    reconciliation.review.length,
    0,
    'Registration requires engineering review'
  );

  const results = [];
  const review = [];

  for (const pending of reconciliation.pending) {
    const issue = issues.find(
      item => item.number === pending.issue
    );

    // Only recover issues created by the approved App.
    if (
      issue.user?.login !==
        'resilience-sim-security-automation[bot]' ||
      issue.performed_via_github_app?.id !== 6288267
    ) {
      review.push({
        issue: pending.issue,
        reason: 'Unverified automation identity'
      });
      continue;
    }

    const matches = findings.filter(
      item => item.fingerprint === pending.fingerprint
    );

    if (matches.length !== 1) {
      review.push({
        issue: pending.issue,
        reason: 'Current vulnerability evidence unavailable'
      });
      continue;
    }

    const finding = {
      ...matches[0],
      action: 'PROPOSE_NEW_ISSUE',
      writeAuthorized: false
    };

    const plan = planRegistration({
      findings: [finding],
      register,
      catalogue,
      associations
    });

    if (plan.ownerReviewRequired.length > 0) {
      review.push({
        issue: pending.issue,
        fingerprint: pending.fingerprint,
        reason: 'Governance target requires owner review',
        ownerReviewRequired: plan.ownerReviewRequired
      });
      continue;
    }

    assert.equal(plan.registrations.length, 1);
    const registration = plan.registrations[0];

    assert.equal(
      issue.title,
      registration.issueTitle
    );

    results.push({
      schema_version: 1,
      fingerprint: pending.fingerprint,
      issue: pending.issue,
      result: 'EXISTING_ISSUE_RECOVERED',
      registerEntry: bindIssueReference(
        registration,
        issue
      ),
      affectedImages: [...new Set(
        finding.exposure.map(item => item.image)
      )].sort(),
      registrationStatus:
        'PENDING_GOVERNANCE_APPROVAL',
      publicationAuthorized: false,
      issueClosureAuthorized: false
    });
  }

  return { results, review };
}

export function prepareRegistrationPR({
  root,
  sourceCommit,
  registrations
}) {
  assert.match(sourceCommit, /^[a-f0-9]{40}$/);

  if (registrations.length === 0) return null;

  function git(cwd, args) {
    return execFileSync('git', args, {
      cwd,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe']
    }).trim();
  }

  assert.equal(
    git(root, ['rev-parse', 'HEAD']),
    sourceCommit
  );

  const temporary = fs.mkdtempSync(
    path.join(os.tmpdir(), 'sec004-register-')
  );

  const worktree = path.join(temporary, 'worktree');
  const input = path.join(temporary, 'registrations.json');

  let added = false;

  try {
    fs.writeFileSync(
      input,
      JSON.stringify(registrations)
    );

    git(root, [
      'worktree', 'add', '--detach',
      worktree, sourceCommit
    ]);

    added = true;

    const result = JSON.parse(
      execFileSync('python3', [
        'scripts/engineering/security/prepare-registration.py',
        GOV,
        input
      ], {
        cwd: worktree,
        encoding: 'utf8'
      })
    );

    if (result.added === 0) return null;

    const changed = git(worktree, [
      'diff', '--name-only'
    ]).split('\n').filter(Boolean).sort();

    assert.deepEqual(changed, FILES);

    git(worktree, ['add', '--', ...FILES]);

    git(worktree, ['diff', '--cached', '--check']);

    assert.equal(
      git(worktree, ['diff', '--name-only']),
      ''
    );

    assert.equal(
      git(worktree, [
        'ls-files', '--others', '--exclude-standard'
      ]),
      ''
    );

    const candidateTree = git(worktree, ['write-tree']);

    return {
      schema_version: 1,
      sourceCommit,
      candidateTree,
      files: FILES,
      branch:
        `automation/sec004-registration-${candidateTree}`,
      validation: 'PASS',
      registrations: result.rows,
      humanApprovalRequired: true,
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
