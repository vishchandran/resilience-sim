import assert from 'node:assert/strict';

const strategies = [
  'OFFICIAL_IMAGE',
  'PACKAGE_REBUILD',
  'SELF_MANAGED'
];

function validateCandidate(candidate) {
  assert.ok(candidate);
  assert.ok(strategies.includes(candidate.strategy));

  for (const field of [
    'resolved',
    'remaining',
    'introduced'
  ]) {
    assert.ok(
      Number.isSafeInteger(candidate[field]) &&
      candidate[field] >= 0,
      `Invalid candidate ${field}`
    );
  }

  for (const field of [
    'identityVerified',
    'inputsPinned',
    'licenseVerified',
    'compatible'
  ]) {
    assert.equal(typeof candidate[field], 'boolean');
  }
}

export function selectRemediation(input) {
  assert.equal(input.schema_version, 1);
  assert.equal(input.platform, 'linux/arm64');
  assert.match(input.component, /^[a-z0-9][a-z0-9-]*$/);

  assert.ok(
    Number.isSafeInteger(input.findings) &&
    input.findings >= 0
  );

  assert.ok(Array.isArray(input.candidates));
  assert.equal(typeof input.selfManagedEnabled, 'boolean');

  const result = {
    schema_version: 1,
    component: input.component,
    decision: 'HOLD_FOR_REVIEW',
    selectedCandidate: null,
    qualificationRequired: true,
    prAuthorized: false,
    humanApprovalRequired: true,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };

  const seen = new Set();

  for (const candidate of input.candidates) {
    validateCandidate(candidate);

    assert.ok(
      !seen.has(candidate.strategy),
      'Duplicate candidate strategy'
    );

    seen.add(candidate.strategy);

    assert.ok(candidate.resolved <= input.findings);

    assert.equal(
      input.findings - candidate.resolved +
        candidate.introduced,
      candidate.remaining
    );
  }

  if (input.findings === 0) {
    result.decision = 'MONITOR';
    result.reason = 'No findings requiring remediation';
    result.qualificationRequired = false;
    return result;
  }

  for (const strategy of strategies) {
    const candidate = input.candidates.find(
      item => item.strategy === strategy
    );

    if (!candidate) continue;

    if (
      strategy === 'SELF_MANAGED' &&
      input.selfManagedEnabled !== true
    ) {
      continue;
    }

    if (
      candidate.identityVerified !== true ||
      candidate.inputsPinned !== true ||
      candidate.licenseVerified !== true ||
      candidate.compatible !== true ||
      candidate.resolved === 0 ||
      candidate.introduced !== 0 ||
      candidate.remaining !== 0
    ) {
      continue;
    }

    result.decision = strategy;
    result.selectedCandidate = strategy;
    result.reason = 'Eligible for controlled qualification';
    return result;
  }

  result.reason = 'No compliant eligible candidate';
  return result;
}
