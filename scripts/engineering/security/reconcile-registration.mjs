import assert from 'node:assert/strict';

const REPO = 'vishchandran/resilience-sim';

export function reconcileRegistration({
  issues,
  register
}) {
  assert.ok(Array.isArray(issues));
  assert.ok(Array.isArray(register));

  const registered = new Set();
  const ids = new Set();
  const fingerprints = new Set();
  const issueNumbers = new Set();

  const pending = [];
  const completed = [];
  const review = [];

  for (const row of register) {
    assert.match(row.ID, /^ISS-\d{3,}$/);
    assert.ok(!ids.has(row.ID));
    assert.ok(!registered.has(row.Ref));

    ids.add(row.ID);
    registered.add(row.Ref);
  }

  for (const issue of issues) {
    if (issue.pull_request) continue;

    const body = issue.body || '';

    const markers = [...body.matchAll(
      /<!-- sec004-fingerprint:([a-f0-9]{64}) -->/g
    )];

    if (markers.length === 0) continue;

    assert.equal(
      markers.length,
      1,
      'Ambiguous issue fingerprint'
    );

    const fingerprint = markers[0][1];

    assert.ok(
      !fingerprints.has(fingerprint),
      'Duplicate security issue fingerprint'
    );

    fingerprints.add(fingerprint);

    assert.ok(Number.isInteger(issue.number));
    assert.ok(issue.number > 0);
    assert.ok(!issueNumbers.has(issue.number));

    issueNumbers.add(issue.number);

    const ref =
      `https://github.com/${REPO}/issues/${issue.number}`;

    assert.equal(issue.html_url, ref);

    const record = {
      issue: issue.number,
      fingerprint,
      reference: ref,
      title: issue.title
    };

    if (registered.has(ref)) {
      completed.push({
        ...record,
        disposition: 'ALREADY_REGISTERED'
      });
      continue;
    }

    if (issue.state !== 'open') {
      review.push({
        ...record,
        disposition: 'REVIEW_CLOSED_UNREGISTERED_ISSUE'
      });
      continue;
    }

    if (!body.includes(
      '<!-- sec004-registration:pending -->'
    )) {
      review.push({
        ...record,
        disposition: 'REVIEW_MISSING_REGISTRATION_MARKER'
      });
      continue;
    }

    pending.push({
      ...record,
      disposition: 'REGISTRATION_REQUIRED'
    });
  }

  return {
    schema_version: 1,
    repository: REPO,
    pending,
    completed,
    review,
    governanceApprovalRequired: true,
    writeAuthorized: false,
    publicationAuthorized: false,
    issueClosureAuthorized: false
  };
}
