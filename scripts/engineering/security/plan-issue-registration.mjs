import assert from 'node:assert/strict';
import {
  resolveRegistrationTarget
} from './resolve-registration-target.mjs';

const REPO = 'vishchandran/resilience-sim';

const PRIORITY = {
  CRITICAL: 'Critical',
  HIGH: 'High',
  MEDIUM: 'Medium',
  LOW: 'Low',
  UNKNOWN: 'Medium'
};

const RANK = {
  UNKNOWN: 2,
  LOW: 1,
  MEDIUM: 2,
  HIGH: 3,
  CRITICAL: 4
};

function text(value) {
  assert.equal(typeof value, 'string');
  assert.ok(value.trim().length > 0);
  return value.replace(/[\r\n\t]+/g, ' ').trim();
}

export function planRegistration({
  findings,
  register,
  catalogue,
  associations
}) {
  assert.ok(Array.isArray(findings));
  assert.ok(Array.isArray(register));

  assert.ok(catalogue && typeof catalogue === 'object');
  assert.ok(!Array.isArray(catalogue));
  assert.ok(Array.isArray(associations));

  const ids = new Set();
  const refs = new Set();
  const fingerprints = new Set();

  let sequence = 0;

  for (const row of register) {
    assert.match(row.ID, /^ISS-\d{3,}$/);
    assert.ok(!ids.has(row.ID));
    assert.ok(!refs.has(row.Ref));

    ids.add(row.ID);
    refs.add(row.Ref);

    sequence = Math.max(
      sequence,
      Number(row.ID.slice(4))
    );
  }

  const registrations = [];
  const ownerReviewRequired = [];

  for (const finding of findings) {
    assert.match(
      finding.fingerprint,
      /^[a-f0-9]{64}$/
    );

    assert.ok(
      !fingerprints.has(finding.fingerprint),
      'Duplicate vulnerability fingerprint'
    );

    fingerprints.add(finding.fingerprint);

    assert.equal(
      finding.action,
      'PROPOSE_NEW_ISSUE'
    );

    assert.equal(finding.writeAuthorized, false);

    const vulnerability = text(finding.id);
    const pkg = text(finding.package);

    assert.ok(Array.isArray(finding.exposure));
    assert.ok(finding.exposure.length > 0);

    let severity = 'LOW';

    for (const exposure of finding.exposure) {
      assert.ok(
        Object.hasOwn(RANK, exposure.severity),
        'Unsupported vulnerability severity'
      );

      if (RANK[exposure.severity] > RANK[severity]) {
        severity = exposure.severity;
      }
    }

    const images = [...new Set(
      finding.exposure.map(item => text(item.image))
    )].sort();

    const versions = [...new Set(
      finding.exposure.map(item => text(item.installed))
    )].sort();

    const resolution = resolveRegistrationTarget({
      finding,
      catalogue,
      associations
    });

    if (resolution.disposition !== 'TARGET_RESOLVED') {
      ownerReviewRequired.push({
        fingerprint: finding.fingerprint,
        vulnerability,
        package: pkg,
        priority: PRIORITY[severity],
        exposure: finding.exposure,
        disposition: resolution.disposition,
        unresolved: resolution.unresolved,
        writeAuthorized: false,
        publicationAuthorized: false,
        issueClosureAuthorized: false
      });
      continue;
    }

    const target = text(resolution.target);

    sequence += 1;

    const id = `ISS-${String(sequence).padStart(3, '0')}`;

    registrations.push({
      fingerprint: finding.fingerprint,
      issueTitle: `${vulnerability}: ${pkg}`,
      marker:
        `<!-- sec004-fingerprint:${finding.fingerprint} -->`,
      registerEntry: {
        ID: id,
        Ref: null,
        Issue: `${vulnerability}: ${pkg}`,
        Description:
          `Affected images: ${images.join(', ')}. ` +
          `Installed versions: ${versions.join(', ')}. ` +
          'Remediation requires validated assessment.',
        Priority: PRIORITY[severity],
        Owner: 'DevSecOps',
        Status: 'Remediation pending',
        Target: target
      },
      issueCreationRequired: true,
      governanceRegistrationRequired: true,
      writeAuthorized: false
    });
  }

  return {
    schema_version: 1,
    repository: REPO,
    registrations,
    ownerReviewRequired,
    writeAuthorized: false,
    governanceApprovalRequired: true,
    publicationAuthorized: false,
    issueClosureAuthorized: false
  };
}

export function bindIssueReference(registration, issue) {
  assert.equal(registration.writeAuthorized, false);
  assert.ok(Number.isInteger(issue.number));
  assert.ok(issue.number > 0);
  assert.equal(issue.state, 'open');
  assert.ok(!issue.pull_request);

  assert.equal(
    issue.html_url,
    `https://github.com/${REPO}/issues/${issue.number}`
  );

  assert.ok(
    issue.body.includes(registration.marker),
    'Issue fingerprint mismatch'
  );

  return {
    ...registration.registerEntry,
    Ref: issue.html_url
  };
}
