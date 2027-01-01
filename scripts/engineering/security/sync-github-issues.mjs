import { appendRegistrationReview } from './registration-review-summary.mjs';
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';

import { reconcile } from './reconcile-issues.mjs';
import { associate } from './associate-issues.mjs';
import { planUpdates } from './github-issue-updates.mjs';
import { planExecution } from './plan-github-execution.mjs';
import { authorizeExecution } from './authorize-execution.mjs';

import {
  executeIssueRegistration
} from './execute-issue-registration.mjs';

import {
  createLiveIssueAdapter
} from './github-issue-adapter.mjs';



import {
  prepareRemediation
} from './prepare-remediation-pr.mjs';

import {
  recoverRegistrations,
  prepareRegistrationPR
} from './prepare-registration-pr.mjs';

import {
  createLivePRAdapter
} from './github-pr-adapter.mjs';

import {
  executeSecurityProposals
} from './execute-security-proposals.mjs';

const REPO = 'vishchandran/resilience-sim';

const IMAGES = [
  'reference-service',
  'python-runtime',
  'validation-probe'
];

const run = path.resolve(process.argv[2] || '');
const mode = process.argv[3] || '--dry-run';

assert.ok([
  '--dry-run',
  '--apply-existing',
  '--apply-controlled'
].includes(mode));

function read(file) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

function write(file, value) {
  fs.writeFileSync(
    file,
    JSON.stringify(value, null, 2) + '\n'
  );
}

function hash(value) {
  return crypto.createHash('sha256')
    .update(value)
    .digest('hex');
}

function gh(args) {
  return execFileSync('gh', args, {
    encoding: 'utf8',
    timeout: 120000,
    maxBuffer: 20 * 1024 * 1024
  });
}

execFileSync('node', [
  'scripts/engineering/security/evidence-integrity.mjs',
  'verify',
  run
], { stdio: 'inherit' });

console.log('PASS: Source-bound evidence verified');

const completion = read(
  `${run}/execution-completion.json`
);

const eligibility = read(
  `${run}/remediation-eligibility.json`
);

const lifecycle = read(
  `${run}/lifecycle-comparison.json`
);

assert.equal(completion.schema_version, 1);
assert.equal(completion.execution, 'PASS');
assert.equal(completion.executionCleanup, 'PASS');
assert.equal(completion.decision, eligibility.decision);

for (const document of [
  completion,
  eligibility,
  lifecycle
]) {
  assert.equal(document.publicationAuthorized, false);
  assert.equal(document.issueClosureAuthorized, false);
}

assert.equal(completion.writeAuthorized, false);

assert.notEqual(
  eligibility.decision,
  'VALIDATION_FAILED'
);

assert.notEqual(
  lifecycle.decision,
  'HOLD_FOR_REVIEW'
);

const completed = Date.parse(completion.completed_at);
const age = Date.now() - completed;

assert.ok(Number.isFinite(completed));
assert.ok(age >= -300000);
assert.ok(age <= 3600000, 'Execution evidence expired');

const snapshot = read(
  `${run}/database-snapshot.json`
);

const databaseContentAge =
  Date.now() - Date.parse(snapshot.metadata.UpdatedAt);
const localSnapshotAge =
  Date.now() - Date.parse(snapshot.metadata.DownloadedAt);
const providerDeadline = Date.parse(snapshot.metadata.NextUpdate);

assert.ok(Number.isFinite(databaseContentAge));
assert.ok(Number.isFinite(localSnapshotAge));
assert.ok(Number.isFinite(providerDeadline));
assert.ok(databaseContentAge >= -300000);
assert.ok(localSnapshotAge >= -300000);
assert.ok(localSnapshotAge <= 86400000);

if (Date.now() > providerDeadline) {
  console.warn('WARNING: Provider database update deadline exceeded during issue reconciliation');
}

console.log('PASS: Successful execution evidence with recent local snapshot');

const findings = [];

const assessmentSources = [
  ...IMAGES.map(image => ({
    image,
    reportPath: `${run}/published/${image}.json`
  })),
  {
    image: 'postgresql',
    reportPath: `${run}/regression/postgresql-baseline.json`
  }
];

for (const { image, reportPath } of assessmentSources) {

  execFileSync('node', [
    'scripts/engineering/security/evaluate-scan.mjs',
    'engineering',
    reportPath
  ], { stdio: 'ignore' });

  const report = read(reportPath);

  assert.equal(report.SchemaVersion, 2);
  assert.equal(report.ArtifactType, 'container_image');
  assert.ok(report.Results.length > 0);

  for (const result of report.Results) {
    for (const item of result.Vulnerabilities || []) {
      findings.push({
        id: item.VulnerabilityID,
        package: item.PkgName,
        ecosystem: result.Type,
        image,
        installed: item.InstalledVersion,
        fixed: item.FixedVersion,
        severity: item.Severity
      });
    }
  }
}

console.log(`Published and managed findings: ${findings.length}`);

const pages = JSON.parse(gh([
  'api',
  '--paginate',
  '--slurp',
  `repos/${REPO}/issues?state=all&per_page=100`
]));

const issues = pages.flat()
  .filter(item => !item.pull_request)
  .map(item => ({
    number: item.number,
    title: item.title,
    body: item.body || '',
    state: item.state.toUpperCase()
  }));

console.log(`Current GitHub issues: ${issues.length}`);

const reconciliation = reconcile(findings, issues);

const association = associate(
  reconciliation,
  read('config/security/issue-associations.json'),
  issues
);

const updates = planUpdates(association, issues);

const manifest = planExecution({
  association,
  updates,
  eligibility,
  lifecycle,
  executionMode: 'LIVE_DRY_RUN'
});

const output = `${run}/github`;
fs.mkdirSync(output, { recursive: true });

write(`${output}/issues.json`, issues);
write(`${output}/reconciliation.json`, reconciliation);
write(`${output}/associations.json`, association);
write(`${output}/issue-update-plan.json`, updates);
write(`${output}/execution-manifest.json`, manifest);

const manifestHash = hash(
  fs.readFileSync(`${output}/execution-manifest.json`)
);

console.log(`Execution manifest SHA256: ${manifestHash}`);

const journal = {
  schema_version: 1,
  repository: REPO,
  mode,
  manifestHash,
  operations: [],
  publicationAuthorized: false,
  issueClosureAuthorized: false
};

const journalPath = `${output}/execution-journal.json`;

write(journalPath, journal);

if (mode === '--apply-existing') {
  assert.equal(
    process.env.SEC004_APPROVED_MANIFEST_SHA256,
    manifestHash,
    'Explicit manifest approval required'
  );

  assert.ok(manifest.operations.every(
    item => item.type === 'UPDATE_EXISTING_ISSUE'
  ), 'Non-update operations require separate review');
}

let authorization = null;
let remediationCandidate = null;

function currentMainCommit() {
  return JSON.parse(gh([
    'api',
    `repos/${REPO}/git/ref/heads/main`
  ])).object.sha;
}

function verifyControlledContext() {
  assert.equal(process.env.GITHUB_ACTIONS, 'true');
  assert.equal(process.env.GITHUB_REPOSITORY, REPO);
  assert.equal(process.env.GITHUB_REF, 'refs/heads/main');

  assert.equal(
    process.env.GITHUB_WORKFLOW_REF,
    `${REPO}/.github/workflows/patch-remediation.yml@refs/heads/main`
  );

  assert.ok([
    'schedule',
    'workflow_dispatch',
    'workflow_run'
  ].includes(process.env.GITHUB_EVENT_NAME));

  const sourceCommit = execFileSync(
    'git', ['rev-parse', 'HEAD'],
    { encoding: 'utf8' }
  ).trim();

  assert.equal(sourceCommit, process.env.GITHUB_SHA);
  assert.equal(sourceCommit, currentMainCommit());

  return sourceCommit;
}

if (mode === '--apply-controlled') {
  const sourceCommit = verifyControlledContext();

  const evidence = read(
    `${run}/eligibility-evidence.json`
  );

  const integrity = read(
    `${run}/evidence-integrity.json`
  );

  assert.equal(integrity.source.commit, sourceCommit);


  const remediationEnabled =
    process.env.SEC004_REMEDIATION_ENABLED === 'true';

  if (
    remediationEnabled &&
    eligibility.prAuthorized === true
  ) {
    remediationCandidate = prepareRemediation({
      root: process.cwd(),
      sourceCommit,
      patch: fs.readFileSync(
        `${run}/candidate.patch`, 'utf8'
      ),
      expectedHash:
        integrity.evidence['candidate.patch'],
      proposals: read(
        `${run}/remediation-proposals.json`
      )
    });

    write(
      `${output}/remediation-pr-candidate.json`,
      remediationCandidate
    );
  }

  authorization = authorizeExecution({
    manifest,
    completion,
    eligibility,
    evidence,
    context: {
      repository: REPO,
      sourceRef: process.env.GITHUB_REF,
      sourceCommit,
      currentMainCommit: currentMainCommit(),
      sourceVerified: true,
      mode: 'CONTROLLED_EXECUTION',
      issueWritesEnabled: true,
      registrationEnabled:
        process.env.SEC004_REGISTRATION_ENABLED === 'true',
      prWritesEnabled: remediationEnabled,
      patchVerified:
        remediationCandidate?.validation === 'PASS'
    }
  });

  write(
    `${output}/execution-authorization.json`,
    authorization
  );

  console.log('PASS: Controlled execution authorization');
}

function currentIssue(number) {
  return JSON.parse(gh([
    'api',
    `repos/${REPO}/issues/${number}`
  ]));
}

for (const operation of manifest.operations) {
  if (operation.type !== 'UPDATE_EXISTING_ISSUE') {
    journal.operations.push({
      ...operation,
      result: 'REVIEW_REQUIRED'
    });

    write(journalPath, journal);
    continue;
  }

  const update = updates.updates.find(
    item => item.issue === operation.issue
  );

  assert.ok(update);

  const current = currentIssue(operation.issue);

  assert.equal(current.state, 'open');

  assert.equal(
    hash(current.body || ''),
    operation.originalBodyHash,
    'Issue changed after planning'
  );

  assert.equal(
    hash(update.proposedBody),
    operation.proposedBodyHash
  );

  fs.writeFileSync(
    `${output}/issue-${operation.issue}-preview.md`,
    update.proposedBody
  );

  const entry = {
    issue: operation.issue,
    result: 'DRY_RUN_VALIDATED'
  };

  journal.operations.push(entry);
  write(journalPath, journal);

  const controlledUpdate =
    mode === '--apply-controlled' &&
    authorization.operations.some(item =>
      item.type === 'UPDATE_EXISTING_ISSUE' &&
      item.issue === operation.issue &&
      item.authorized === true &&
      item.disposition === 'EXECUTE_EXISTING_UPDATE' &&
      item.originalBodyHash === operation.originalBodyHash &&
      item.proposedBodyHash === operation.proposedBodyHash
    );

  if (mode === '--apply-existing' || controlledUpdate) {
    if (controlledUpdate) {
      verifyControlledContext();

      execFileSync('node', [
        'scripts/engineering/security/evidence-integrity.mjs',
        'verify',
        run
      ], { stdio: 'ignore' });
    }

    const latest = currentIssue(operation.issue);

    assert.equal(latest.state, 'open');
    assert.equal(
      hash(latest.body || ''),
      operation.originalBodyHash
    );

    entry.result = 'UPDATE_ATTEMPTED';
    write(journalPath, journal);

    gh([
      'issue', 'edit',
      String(operation.issue),
      '--repo', REPO,
      '--body-file',
      `${output}/issue-${operation.issue}-preview.md`
    ]);

    const verified = currentIssue(operation.issue);

    assert.equal(verified.state, 'open');
    assert.equal(
      hash(verified.body || ''),
      operation.proposedBodyHash
    );

    entry.result = 'UPDATE_VERIFIED';
    write(journalPath, journal);
  }

  console.log(
    `Issue #${operation.issue}: ${entry.result}`
  );
}


if (mode === '--apply-controlled') {
  verifyControlledContext();

  const registrationContext = JSON.parse(
    execFileSync('python3', [
      'scripts/engineering/security/read-registration-context.py'
    ], {
      encoding: 'utf8',
      timeout: 30000
    })
  );

  assert.equal(registrationContext.schema_version, 2);
  assert.equal(
    registrationContext.governanceApprovalRequired,
    true
  );
  assert.equal(
    registrationContext.writeAuthorized,
    false
  );

  const registrationEnabled =
    process.env.SEC004_REGISTRATION_ENABLED === 'true';

  const adapter = createLiveIssueAdapter({
    output,
    writesEnabled: registrationEnabled,

    verifyContext() {
      verifyControlledContext();

      execFileSync('node', [
        'scripts/engineering/security/evidence-integrity.mjs',
        'verify',
        run
      ], {
        stdio: 'ignore'
      });
    }
  });

  const registration = await executeIssueRegistration({
    authorization,
    findings: association.unmatched,
    register: registrationContext.register,
    catalogue: registrationContext.catalogue,
    associations: registrationContext.associations,
    adapter
  });

  write(
    `${output}/registration-execution.json`,
    registration
  );

  console.log(
    `Pending registrations: ${
      registration.pendingRegistrations.length
    }`
  );

  console.log(
    `Owner review required: ${
      registration.ownerReviewRequired.length
    }`
  );

  appendRegistrationReview({
    ownerReviewRequired: registration.ownerReviewRequired
  });

  if (registration.ownerReviewRequired.length > 0) {
    console.log(
      '::warning::SEC-004 findings require owner review of governance targets'
    );
  }

  console.log(
    'PASS: Issue registration orchestration completed'
  );

  const remediationEnabled =
    process.env.SEC004_REMEDIATION_ENABLED === 'true';

  let registrationCandidate = null;

  if (registrationEnabled) {
    const currentIssues = await adapter.listIssues();

    const recovered = recoverRegistrations({
      issues: currentIssues,
      findings: reconciliation.actions,
      register: registrationContext.register,
      catalogue: registrationContext.catalogue,
    associations: registrationContext.associations
    });

    write(
      `${output}/registration-recovery.json`,
      recovered
    );

    if (recovered.review.length > 0) {
      appendRegistrationReview({
        recoveryReview: recovered.review
      });
      console.log(
        '::warning::SEC-004 registration recovery requires owner review'
      );
    }

    const combined = new Map();

    for (const result of [
      ...registration.results,
      ...recovered.results
    ]) {
      combined.set(result.issue, result);
    }

    registrationCandidate = prepareRegistrationPR({
      root: process.cwd(),
      sourceCommit: verifyControlledContext(),
      registrations: [...combined.values()]
    });

    if (registrationCandidate) {
      write(
        `${output}/registration-pr-candidate.json`,
        registrationCandidate
      );
    }
  }

  if (registrationCandidate || remediationCandidate) {
    const prAdapter = createLivePRAdapter({
      writesEnabled: true,

      verifyContext() {
        verifyControlledContext();

        execFileSync('node', [
          'scripts/engineering/security/evidence-integrity.mjs',
          'verify',
          run
        ], {
          stdio: 'ignore'
        });
      }
    });

    const prResults = await executeSecurityProposals({
      authorization,
      registration: registrationCandidate,
      remediation: remediationCandidate,
      registrationEnabled,
      remediationEnabled,
      adapter: prAdapter,

      record(entry) {
        fs.appendFileSync(
          `${output}/pr-execution-journal.jsonl`,
          JSON.stringify(entry) + '\\n'
        );
      }
    });

    write(
      `${output}/pr-execution-result.json`,
      prResults
    );
  }

}

console.log(JSON.stringify(journal, null, 2));
console.log('PASS: GitHub integration execution');
