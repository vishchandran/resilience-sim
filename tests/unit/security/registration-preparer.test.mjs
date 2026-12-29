import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

import {
  planRegistration,
  bindIssueReference
} from '../../../scripts/engineering/security/plan-issue-registration.mjs';

import {
  recoverRegistrations
} from '../../../scripts/engineering/security/prepare-registration-pr.mjs';

const ROOT = process.cwd();
const GOV = path.join(
  ROOT, 'docs/00-program-governance'
);

const SECURITY = path.join(
  ROOT, 'scripts/engineering/security'
);

const env = {
  ...process.env,
  PYTHONDONTWRITEBYTECODE: '1'
};

const context = JSON.parse(execFileSync(
  'python3',
  [path.join(SECURITY, 'read-registration-context.py')],
  { cwd: ROOT, encoding: 'utf8', env }
));

const target = context.catalogue['WBS-004.02'].target;

const finding = {
  fingerprint: 'a'.repeat(64),
  id: 'CVE-SYNTHETIC-PREPARER',
  package: 'synthetic-package',
  action: 'PROPOSE_NEW_ISSUE',
  writeAuthorized: false,
  exposure: [{
    image: 'loki',
    installed: '1.0',
    fixed: '1.1',
    severity: 'HIGH'
  }]
};

const plan = planRegistration({
  findings: [finding],
  register: context.register,
  catalogue: context.catalogue,
  associations: context.associations
});

assert.equal(plan.registrations.length, 1);

const proposed = plan.registrations[0];

const issue = {
  number: 999999,
  title: proposed.issueTitle,
  state: 'open',
  html_url:
    'https://github.com/vishchandran/resilience-sim/issues/999999',
  body:
    proposed.marker + '\n' +
    '<!-- sec004-registration:pending -->',
  user: {
    login: 'resilience-sim-security-automation[bot]'
  },
  performed_via_github_app: {
    id: 6288267
  }
};

function registration() {
  return {
    schema_version: 1,
    fingerprint: finding.fingerprint,
    issue: issue.number,
    result: 'ISSUE_CREATION_VERIFIED',
    registerEntry: bindIssueReference(proposed, issue),
    affectedImages: ['loki'],
    registrationStatus: 'PENDING_GOVERNANCE_APPROVAL',
    publicationAuthorized: false,
    issueClosureAuthorized: false
  };
}

function fixture(fn) {
  const temporary = fs.mkdtempSync(
    path.join(os.tmpdir(), 'sec004-preparer-test-')
  );

  try {
    const governance = path.join(temporary, 'governance');
    fs.cpSync(GOV, governance, { recursive: true });

    const input = path.join(temporary, 'registrations.json');

    const register = path.join(
      governance, 'engineering-issues-register.csv'
    );

    const markdown = path.join(
      governance, 'engineering-issues-register.md'
    );

    function snapshot() {
      return [
        fs.readFileSync(register, 'utf8'),
        fs.readFileSync(markdown, 'utf8')
      ];
    }

    function prepare(records) {
      fs.writeFileSync(input, JSON.stringify(records));

      return JSON.parse(execFileSync(
        'python3',
        [
          path.join(SECURITY, 'prepare-registration.py'),
          governance,
          input
        ],
        {
          cwd: ROOT,
          encoding: 'utf8',
          env,
          stdio: ['ignore', 'pipe', 'pipe']
        }
      ));
    }

    fn({ prepare, snapshot });
  } finally {
    fs.rmSync(temporary, {
      recursive: true,
      force: true
    });
  }
}

test('Approved registration prepares one governance row', () => {
  fixture(({ prepare }) => {
    const result = prepare([registration()]);

    assert.equal(result.added, 1);
    assert.equal(result.existing, context.register.length);
    assert.equal(result.rows[0].Target, target);
    assert.equal(result.mergeAuthorized, false);
    assert.equal(result.governanceApprovalRequired, true);
  });
});

test('Repeated preparation is idempotent', () => {
  fixture(({ prepare, snapshot }) => {
    prepare([registration()]);

    const before = snapshot();
    const result = prepare([registration()]);

    assert.equal(result.added, 0);
    assert.deepEqual(snapshot(), before);
  });
});

test('Empty registration batch leaves governance unchanged', () => {
  fixture(({ prepare, snapshot }) => {
    const before = snapshot();

    assert.equal(prepare([]).added, 0);
    assert.deepEqual(snapshot(), before);
  });
});

const invalidCases = [
  [
    'Unrelated valid release target',
    item => {
      item.registerEntry.Target =
        context.catalogue['R1-G3'].target;
    }
  ],
  [
    'Missing affected image identities',
    item => { delete item.affectedImages; }
  ],
  [
    'Unknown component',
    item => { item.affectedImages = ['unknown']; }
  ],
  [
    'Partially mapped exposure',
    item => { item.affectedImages.push('unknown'); }
  ],
  [
    'Completed milestone',
    item => {
      item.registerEntry.Target =
        context.catalogue['WBS-004.01'].target;
    }
  ],
  [
    'Unapproved maintenance target',
    item => {
      item.registerEntry.Target = 'Parallel maintenance';
    }
  ],
  [
    'Obsolete lifecycle gate',
    item => {
      item.registerEntry.Target =
        'Before Pre-Prod — Mar 15, 2027 [LIFE-G3]';
    }
  ],
  [
    'Unauthorized publication',
    item => { item.publicationAuthorized = true; }
  ],
  [
    'Unauthorized issue closure',
    item => { item.issueClosureAuthorized = true; }
  ]
];

for (const [name, mutate] of invalidCases) {
  test(`${name} rejected without governance writes`, () => {
    fixture(({ prepare, snapshot }) => {
      const before = snapshot();
      const item = registration();

      mutate(item);

      assert.throws(() => prepare([item]));
      assert.deepEqual(snapshot(), before);
    });
  });
}

test('Recovered registration preserves affected identities', () => {
  const recovered = recoverRegistrations({
    issues: [issue],
    findings: [finding],
    register: context.register,
    catalogue: context.catalogue,
    associations: context.associations
  });

  assert.equal(recovered.results.length, 1);
  assert.equal(recovered.review.length, 0);

  assert.deepEqual(
    recovered.results[0].affectedImages,
    ['loki']
  );

  fixture(({ prepare }) => {
    const result = prepare(recovered.results);

    assert.equal(result.added, 1);
    assert.equal(result.rows[0].Target, target);
  });
});

test('Unmapped recovery remains visible without registration', () => {
  const result = recoverRegistrations({
    issues: [issue],
    findings: [finding],
    register: context.register,
    catalogue: context.catalogue,
    associations: []
  });

  assert.equal(result.results.length, 0);
  assert.equal(result.review.length, 1);
});
