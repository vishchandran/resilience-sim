import assert from 'node:assert/strict';
import crypto from 'node:crypto';

export function fingerprint(finding) {
  for (const field of ['id', 'package', 'ecosystem']) {
    assert.equal(typeof finding[field], 'string');
    assert.ok(finding[field].trim());
  }

  const identity = JSON.stringify([
    finding.id.toUpperCase(),
    finding.package,
    finding.ecosystem
  ]);

  return crypto.createHash('sha256')
    .update(identity)
    .digest('hex');
}

export function reconcile(findings, issues) {
  assert.ok(Array.isArray(findings));
  assert.ok(Array.isArray(issues));

  const grouped = new Map();

  for (const finding of findings) {
    const key = fingerprint(finding);

    assert.equal(typeof finding.image, 'string');
    assert.ok(finding.image);

    if (!grouped.has(key)) {
      grouped.set(key, {
        fingerprint: key,
        id: finding.id.toUpperCase(),
        package: finding.package,
        ecosystem: finding.ecosystem,
        exposure: []
      });
    }

    const entry = grouped.get(key);

    const exposure = {
      image: finding.image,
      installed: finding.installed || '',
      fixed: finding.fixed || '',
      severity: finding.severity || 'UNKNOWN'
    };

    if (!entry.exposure.some(item =>
      JSON.stringify(item) === JSON.stringify(exposure)
    )) {
      entry.exposure.push(exposure);
    }
  }

  const actions = [];

  for (const entry of grouped.values()) {
    entry.exposure.sort((a, b) =>
      JSON.stringify(a).localeCompare(JSON.stringify(b))
    );

    const marker =
      `<!-- sec004-fingerprint:${entry.fingerprint} -->`;

    const matches = issues.filter(issue =>
      (issue.body || '').includes(marker)
    );

    const exposureHash = crypto.createHash('sha256')
      .update(JSON.stringify(entry.exposure))
      .digest('hex');

    const exposureMarker =
      `<!-- sec004-exposure:${exposureHash} -->`;

    let action;
    let issueNumber = null;

    if (matches.length > 1) {
      action = 'HOLD_DUPLICATE';

    } else if (matches.length === 1) {
      issueNumber = matches[0].number;

      if (matches[0].state !== 'OPEN') {
        action = 'REVIEW_CLOSED_ISSUE';

      } else if (
        (matches[0].body || '').includes(exposureMarker)
      ) {
        action = 'NO_CHANGE';

      } else {
        action = 'UPDATE_EXISTING';
      }

    } else {
      const legacy = issues.filter(issue =>
        !/<!-- sec004-fingerprint:/.test(issue.body || '') &&
        `${issue.title}\n${issue.body || ''}`
          .toUpperCase()
          .includes(entry.id)
      );

      if (legacy.length > 0) {
        action = 'REVIEW_LEGACY_MATCH';

        if (legacy.length === 1) {
          issueNumber = legacy[0].number;
        }

      } else {
        action = 'PROPOSE_NEW_ISSUE';
      }
    }

    actions.push({
      ...entry,
      action,
      issueNumber,
      marker,
      exposureMarker,
      writeAuthorized: false,
      closureAuthorized: false
    });
  }

  return {
    schema_version: 1,
    findings: findings.length,
    uniqueVulnerabilities: grouped.size,
    actions,
    writeAuthorized: false,
    closureAuthorized: false
  };
}
