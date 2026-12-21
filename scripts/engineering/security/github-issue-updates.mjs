import assert from 'node:assert/strict';

const START = '<!-- sec004-managed-start -->';
const END = '<!-- sec004-managed-end -->';

function safe(value) {
  return String(value ?? '')
    .replace(/[\r\n]+/g, ' ')
    .replace(/\|/g, '\\|')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/@/g, '&#64;');
}

export function renderAssessment(action) {
  assert.ok(Number.isInteger(action.issue));
  assert.ok(action.issue > 0);

  assert.match(
    action.marker,
    /^<!-- sec004-family-exposure:[a-f0-9]{64} -->$/
  );

  assert.ok(Array.isArray(action.findings));
  assert.ok(action.findings.length > 0);

  const lines = [
    START,
    action.marker,
    '',
    '## Automated security assessment',
    '',
    `Package family: ${safe(action.family)}`,
    '',
    `Engineering reference: ${safe(action.engineeringIssue)}`,
    '',
    `Unique CVEs: ${action.uniqueCVEs.length}`,
    '',
    `Vulnerability identities: ${action.uniqueIdentities}`,
    '',
    `Image exposures: ${action.exposures}`,
    '',
    '| CVE | Package | Image | Severity | Installed | Fixed version |',
    '|---|---|---|---|---|---|'
  ];

  for (const finding of action.findings) {
    for (const exposure of finding.exposure) {
      lines.push([
        '',
        safe(finding.id),
        safe(finding.package),
        safe(exposure.image),
        safe(exposure.severity),
        safe(exposure.installed),
        safe(exposure.fixed || 'Not reported'),
        ''
      ].join(' | '));
    }
  }

  lines.push(
    '',
    'A reported fixed version does not establish ARM64 patch availability.',
    '',
    'Remediation requires rebuild, regression and security verification.',
    '',
    'This assessment does not authorize publication or issue closure.',
    '',
    END
  );

  return lines.join('\n');
}

export function mergeAssessment(body, assessment) {
  assert.equal(typeof body, 'string');
  assert.equal(typeof assessment, 'string');

  const starts = body.split(START).length - 1;
  const ends = body.split(END).length - 1;

  assert.equal(starts, ends);
  assert.ok(starts <= 1);

  if (starts === 0) {
    return body.trimEnd() + '\n\n' + assessment + '\n';
  }

  const start = body.indexOf(START);
  const end = body.indexOf(END);

  assert.ok(end > start);

  return body.slice(0, start) +
    assessment +
    body.slice(end + END.length);
}

export function planUpdates(association, issues) {
  assert.equal(association.schema_version, 1);
  assert.equal(association.writeAuthorized, false);
  assert.equal(association.closureAuthorized, false);

  assert.ok(Array.isArray(association.actions));
  assert.ok(Array.isArray(issues));

  const updates = [];
  const used = new Set();

  for (const action of association.actions) {
    assert.equal(action.writeAuthorized, false);
    assert.equal(action.closureAuthorized, false);

    assert.ok(!used.has(action.issue));
    used.add(action.issue);

    const matches = issues.filter(
      issue => issue.number === action.issue
    );

    assert.equal(matches.length, 1);

    const issue = matches[0];

    if (action.action === 'REVIEW_CLOSED_ISSUE') {
      assert.equal(issue.state, 'CLOSED');
      continue;
    }

    assert.equal(issue.state, 'OPEN');

    if (action.action === 'NO_CHANGE') {
      continue;
    }

    assert.equal(
      action.action,
      'PROPOSE_EXISTING_ISSUE_UPDATE'
    );

    const original = issue.body || '';

    const proposed = mergeAssessment(
      original,
      renderAssessment(action)
    );

    if (proposed !== original) {
      updates.push({
        issue: issue.number,
        title: issue.title,
        originalBody: original,
        proposedBody: proposed,
        operation: 'UPDATE_BODY',
        writeAuthorized: false
      });
    }
  }

  return {
    schema_version: 1,
    repository: 'vishchandran/resilience-sim',
    mode: 'DRY_RUN',
    updates,
    writeAuthorized: false,
    publicationAuthorized: false,
    issueClosureAuthorized: false
  };
}
