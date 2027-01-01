import assert from 'node:assert/strict';

const SHA = /^sha256:[a-f0-9]{64}$/;

export function evaluateQualificationReuse(input) {
  assert.equal(input.schema_version, 1);
  assert.equal(input.platform, 'linux/arm64');

  assert.equal(typeof input.component, 'string');
  assert.match(input.component, /^[a-z0-9][a-z0-9-]*$/);

  for (const field of [
    'scanVerified',
    'scanIdentityMatches',
    'materialInputsVerified',
    'materialInputsChanged',
    'eligiblePatchAvailable',
    'candidateInputsVerified',
    'attemptHistoryVerified'
  ]) {
    assert.equal(typeof input[field], 'boolean');
  }

  assert.ok(
    Number.isSafeInteger(input.actionableFindings) &&
    input.actionableFindings >= 0
  );

  assert.ok(Array.isArray(input.previousAttempts));

  for (const attempt of input.previousAttempts) {
    assert.match(attempt.fingerprint, SHA);
    assert.ok([
      'QUALIFIED',
      'PR_OPEN',
      'IN_PROGRESS',
      'FAILED',
      'BLOCKED'
    ].includes(attempt.status));
  }

  const accepted = input.acceptedQualification ?? null;

  if (accepted !== null) {
    assert.equal(accepted.component, input.component);
    assert.equal(accepted.platform, input.platform);
    assert.equal(accepted.status, 'accepted');
    assert.match(accepted.identity, SHA);
    assert.ok([
      'manifest-digest',
      'local-image-id'
    ].includes(accepted.identityType));
  }

  if (input.candidateFingerprint != null) {
    assert.match(input.candidateFingerprint, SHA);
  }

  const result = {
    schema_version: 1,
    component: input.component,
    decision: 'HOLD_FOR_REVIEW',
    reason: null,
    rebuildRequired: false,
    historicalQualificationRetained: accepted !== null,
    freshQualificationRequired: false,
    humanApprovalRequired: true,
    executionAuthorized: false,
    prAuthorized: false,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };

  function decide(decision, reason) {
    return { ...result, decision, reason };
  }

  if (!input.scanVerified || !input.scanIdentityMatches) {
    return decide(
      'HOLD_FOR_REVIEW',
      'Missing or inconsistent current scan evidence'
    );
  }

  if (!input.materialInputsVerified) {
    return decide(
      'HOLD_FOR_REVIEW',
      'Material build inputs not verified'
    );
  }

  if (input.actionableFindings === 0) {
    if (input.materialInputsChanged) {
      return decide(
        'HOLD_FOR_REVIEW',
        'Changed build inputs require separate assessment'
      );
    }

    if (accepted !== null) {
      return decide(
        'RETAIN_QUALIFICATION',
        'Accepted qualification and unchanged inputs'
      );
    }

    return decide(
      'MONITOR',
      'No actionable vulnerability'
    );
  }

  if (!input.eligiblePatchAvailable) {
    return decide(
      'MONITOR_NO_ELIGIBLE_PATCH',
      'Actionable vulnerability without eligible remediation'
    );
  }

  if (
    !input.candidateInputsVerified ||
    !input.candidateFingerprint ||
    !input.attemptHistoryVerified
  ) {
    return decide(
      'HOLD_FOR_REVIEW',
      'Candidate identity or attempt history not verified'
    );
  }

  const attempts = input.previousAttempts.filter(
    attempt =>
      attempt.fingerprint === input.candidateFingerprint
  );

  if (attempts.length > 0) {
    return decide(
      'HOLD_EXISTING_ATTEMPT',
      'Identical remediation inputs previously attempted'
    );
  }

  if (!input.materialInputsChanged) {
    return decide(
      'HOLD_FOR_REVIEW',
      'No verified material remediation input change'
    );
  }

  return {
    ...decide(
      'PLAN_AFFECTED_REBUILD',
      'Eligible remediation with changed material inputs'
    ),
    rebuildRequired: true,
    freshQualificationRequired: true
  };
}

// Retry eligibility is not execution authorization.
// History must be independently verified by the caller.
export function evaluateRemediationRetry(input) {
  assert.equal(input.schema_version, 1);

  assert.match(
    input.fingerprint,
    /^sha256:[a-f0-9]{64}$/
  );

  assert.equal(
    typeof input.historyVerified,
    'boolean'
  );

  assert.ok(Array.isArray(input.attempts));

  const statuses = new Set([
    'QUALIFIED',
    'PR_OPEN',
    'IN_PROGRESS',
    'FAILED',
    'BLOCKED'
  ]);

  const failureClasses = new Set([
    'TRANSIENT_INFRASTRUCTURE',
    'SECURITY',
    'FUNCTIONAL',
    'CAPACITY',
    'RECOVERY',
    'POLICY',
    'UNKNOWN'
  ]);

  const seen = new Set();

  for (const attempt of input.attempts) {
    assert.match(
      attempt.fingerprint,
      /^sha256:[a-f0-9]{64}$/
    );

    assert.match(
      attempt.attemptId,
      /^[a-zA-Z0-9._-]{1,128}$/
    );

    assert.ok(!seen.has(attempt.attemptId));
    seen.add(attempt.attemptId);

    assert.ok(statuses.has(attempt.status));

    if (attempt.status === 'FAILED') {
      assert.ok(
        failureClasses.has(attempt.failureClass)
      );
    }
  }

  const matching = input.attempts.filter(
    attempt => attempt.fingerprint === input.fingerprint
  );

  const result = {
    schema_version: 1,
    fingerprint: input.fingerprint,
    previousAttempts: matching.length,
    maximumAttempts: 2,
    decision: 'HOLD_FOR_REVIEW',
    retryEligible: false,
    firstAttemptEligible: false,
    executionAuthorized: false,
    prAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false
  };

  if (!input.historyVerified) {
    result.decision = 'HOLD_UNVERIFIED_HISTORY';
    return result;
  }

  if (matching.some(a => a.status === 'IN_PROGRESS')) {
    result.decision = 'HOLD_IN_PROGRESS';
    return result;
  }

  if (matching.some(a => a.status === 'PR_OPEN')) {
    result.decision = 'HOLD_EXISTING_PR';
    return result;
  }

  if (matching.some(a => a.status === 'QUALIFIED')) {
    result.decision = 'REVIEW_QUALIFICATION_REUSE';
    return result;
  }

  if (matching.length === 0) {
    result.decision = 'FIRST_ATTEMPT_ELIGIBLE';
    result.firstAttemptEligible = true;
    return result;
  }

  if (matching.some(a =>
    a.status === 'BLOCKED' ||
    (
      a.status === 'FAILED' &&
      a.failureClass !== 'TRANSIENT_INFRASTRUCTURE'
    )
  )) {
    result.decision = 'HOLD_ENGINEERING_FAILURE';
    return result;
  }

  if (matching.length >= result.maximumAttempts) {
    result.decision = 'HOLD_RETRY_LIMIT';
    return result;
  }

  if (matching.every(a =>
    a.status === 'FAILED' &&
    a.failureClass === 'TRANSIENT_INFRASTRUCTURE'
  )) {
    result.decision = 'RETRY_ELIGIBLE';
    result.retryEligible = true;
  }

  return result;
}

// Unified planning decision. Neither historical evidence nor retry
// eligibility independently grants execution authorization.
export function evaluateRemediationExecution(input) {
  const reuse = evaluateQualificationReuse(input);

  const result = {
    ...reuse,
    retryDecision: null,
    attemptRequired: false,
    executionAuthorized: false
  };

  if (![
    'PLAN_AFFECTED_REBUILD',
    'HOLD_EXISTING_ATTEMPT'
  ].includes(reuse.decision)) {
    return result;
  }

  if (!input.materialInputsChanged) {
    return {
      ...result,
      decision: 'HOLD_FOR_REVIEW',
      reason: 'No verified material remediation input change',
      rebuildRequired: false,
      freshQualificationRequired: false
    };
  }

  const retry = evaluateRemediationRetry({
    schema_version: 1,
    fingerprint: input.candidateFingerprint,
    historyVerified: input.attemptHistoryVerified,
    attempts: input.previousAttempts
  });

  const eligible =
    retry.firstAttemptEligible || retry.retryEligible;

  return {
    ...result,
    decision: eligible
      ? 'PLAN_AFFECTED_REBUILD'
      : retry.decision,
    reason: eligible
      ? 'Eligible for controlled qualification planning'
      : 'Existing attempt requires reconciliation',
    retryDecision: retry.decision,
    attemptRequired: eligible,
    rebuildRequired: eligible,
    freshQualificationRequired: eligible,
    executionAuthorized: false
  };
}
