import assert from 'node:assert/strict';

import {
  bindIssueReference
} from './plan-issue-registration.mjs';

const REPO = 'vishchandran/resilience-sim';

function escape(value) {
  return String(value ?? '')
    .replace(/[\r\n\t]+/g, ' ')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/@/g, '&#64;')
    .replace(/\|/g, '\\|');
}

export function renderIssue(registration, finding) {
  assert.equal(
    registration.fingerprint,
    finding.fingerprint
  );

  assert.match(
    finding.fingerprint,
    /^[a-f0-9]{64}$/
  );

  assert.equal(
    registration.marker,
    `<!-- sec004-fingerprint:${finding.fingerprint} -->`
  );

  assert.equal(finding.action, 'PROPOSE_NEW_ISSUE');
  assert.equal(finding.writeAuthorized, false);
  assert.equal(registration.writeAuthorized, false);

  const row = registration.registerEntry;

  const lines = [
    registration.marker,
    '<!-- sec004-registration:pending -->',
    '',
    '## Security vulnerability assessment',
    '',
    `- Vulnerability: ${escape(finding.id)}`,
    `- Package: ${escape(finding.package)}`,
    `- Priority: ${escape(row.Priority)}`,
    `- Proposed owner: ${escape(row.Owner)}`,
    `- Proposed target: ${escape(row.Target)}`,
    '',
    '### Affected runtime images',
    '',
    '| Image | Installed | Fixed | Severity |',
    '|---|---|---|---|'
  ];

  for (const item of finding.exposure) {
    lines.push(
      `| ${escape(item.image)} | ` +
      `${escape(item.installed)} | ` +
      `${escape(item.fixed || 'Not available')} | ` +
      `${escape(item.severity)} |`
    );
  }

  lines.push(
    '',
    '### Closure criteria',
    '',
    '- Validate the remediation candidate.',
    '- Complete runtime and functional regression.',
    '- Rescan all affected runtime images.',
    '- Verify replacement of affected published artifacts.',
    '- Obtain the required security and governance approvals.',
    '',
    '### Governance registration',
    '',
    'Engineering Issues Register entry pending approval.',
    '',
    'This issue does not authorize publication, deployment,',
    'automatic merging or issue closure.',
    ''
  );

  return lines.join('\n');
}

export async function createOrRecoverIssue({
  registration,
  finding,
  authorization,
  adapter
}) {
  assert.equal(authorization.repository, REPO);
  assert.equal(
    authorization.mode,
    'CONTROLLED_EXECUTION'
  );

  assert.equal(authorization.writeAuthorized, true);
  assert.equal(authorization.mergeAuthorized, false);
  assert.equal(authorization.publicationAuthorized, false);
  assert.equal(authorization.deploymentAuthorized, false);
  assert.equal(authorization.issueClosureAuthorized, false);

  const approved = authorization.operations.filter(
    item =>
      item.type === 'REVIEW_NEW_ISSUE' &&
      item.fingerprint === registration.fingerprint &&
      item.disposition === 'EXECUTE_NEW_ISSUE' &&
      item.authorized === true
  );

  assert.equal(approved.length, 1);

  const body = renderIssue(registration, finding);

  await adapter.verifyContext();

  const issues = await adapter.listIssues();

  assert.ok(Array.isArray(issues));

  const matches = issues.filter(
    item =>
      !item.pull_request &&
      (item.body || '').includes(registration.marker)
  );

  assert.ok(
    matches.length <= 1,
    'Duplicate issue fingerprints require review'
  );

  let issue;
  let result;

  if (matches.length === 1) {
    assert.equal(
      matches[0].state,
      'open',
      'Closed issue requires manual review'
    );

    issue = await adapter.getIssue(matches[0].number);
    result = 'EXISTING_ISSUE_RECOVERED';

  } else {
    const legacy = issues.filter(
      item =>
        !item.pull_request &&
        `${item.title || ''}\n${item.body || ''}`
          .toUpperCase()
          .includes(finding.id.toUpperCase())
    );

    assert.equal(
      legacy.length,
      0,
      'Potential existing vulnerability issue requires review'
    );

    await adapter.verifyContext();

    const created = await adapter.createIssue({
      title: registration.issueTitle,
      body
    });

    assert.ok(Number.isInteger(created.number));
    assert.ok(created.number > 0);

    issue = await adapter.getIssue(created.number);
    result = 'ISSUE_CREATION_VERIFIED';
  }

  const registerEntry = bindIssueReference(
    registration,
    issue
  );

  return {
    schema_version: 1,
    fingerprint: finding.fingerprint,
    issue: issue.number,
    result,
    registerEntry,
    affectedImages: [...new Set(
      finding.exposure.map(item => item.image)
    )].sort(),
    registrationStatus: 'PENDING_GOVERNANCE_APPROVAL',
    publicationAuthorized: false,
    issueClosureAuthorized: false
  };
}
