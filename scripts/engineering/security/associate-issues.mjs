import assert from 'node:assert/strict';
import crypto from 'node:crypto';

export function associate(reconciliation, config, issues) {
  assert.equal(reconciliation.schema_version, 1);
  assert.equal(config.schema_version, 1);
  assert.equal(
    config.repository,
    'vishchandran/resilience-sim'
  );

  assert.ok(Array.isArray(reconciliation.actions));
  assert.ok(Array.isArray(config.associations));
  assert.ok(Array.isArray(issues));

  const mappings = new Map();
  const groups = new Map();
  const usedIssues = new Set();
  const unmatched = [];

  for (const association of config.associations) {
    assert.ok(Number.isInteger(association.issue));
    assert.ok(association.issue > 0);
    assert.ok(!usedIssues.has(association.issue));

    usedIssues.add(association.issue);

    const matches = issues.filter(
      issue => issue.number === association.issue
    );

    assert.equal(matches.length, 1);
    assert.ok(
      ['OPEN', 'CLOSED'].includes(matches[0].state),
      `Invalid issue state: #${association.issue}`
    );

    assert.ok(Array.isArray(association.packages));
    assert.ok(association.packages.length > 0);

    for (const pkg of association.packages) {
      const key = JSON.stringify([
        association.ecosystem,
        pkg
      ]);

      assert.ok(
        !mappings.has(key),
        `Duplicate association: ${key}`
      );

      mappings.set(key, association);
    }
  }

  for (const finding of reconciliation.actions) {
    const key = JSON.stringify([
      finding.ecosystem,
      finding.package
    ]);

    const association = mappings.get(key);

    if (!association) {
      unmatched.push(finding);
      continue;
    }

    if (!groups.has(association.issue)) {
      groups.set(association.issue, {
        issue: association.issue,
        engineeringIssue: association.engineering_issue,
        family: association.id,
        owner: association.owner,
        findings: []
      });
    }

    groups.get(association.issue).findings.push({
      id: finding.id,
      package: finding.package,
      fingerprint: finding.fingerprint,
      exposure: finding.exposure
    });
  }

  const actions = [];

  for (const group of groups.values()) {
    group.findings.sort((a, b) =>
      a.fingerprint.localeCompare(b.fingerprint)
    );

    const hash = crypto.createHash('sha256')
      .update(JSON.stringify(group.findings))
      .digest('hex');

    const marker =
      `<!-- sec004-family-exposure:${hash} -->`;

    const issue = issues.find(
      item => item.number === group.issue
    );

    actions.push({
      ...group,
      uniqueIdentities: group.findings.length,
      uniqueCVEs: [...new Set(
        group.findings.map(item => item.id)
      )].sort(),
      exposures: group.findings.reduce(
        (total, item) => total + item.exposure.length,
        0
      ),
      marker,
      action: issue.state === 'CLOSED'
        ? 'REVIEW_CLOSED_ISSUE'
        : (issue.body || '').includes(marker)
          ? 'NO_CHANGE'
          : 'PROPOSE_EXISTING_ISSUE_UPDATE',
      writeAuthorized: false,
      closureAuthorized: false
    });
  }

  return {
    schema_version: 1,
    actions,
    unmatched,
    writeAuthorized: false,
    closureAuthorized: false
  };
}
