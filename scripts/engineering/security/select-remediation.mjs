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

export function routeRemediationPreparation(report, assessment) {
  assert.equal(report.schema_version, 1);
  assert.equal(assessment.schema_version, 1);
  assert.equal(assessment.assessmentMode, 'OFFICIAL_ONLY');
  assert.equal(typeof report.coverageComplete, 'boolean');
  assert.ok(Array.isArray(assessment.assessments));
  assert.ok(Array.isArray(report.plan.packageCandidates));
  assert.ok(Array.isArray(report.plan.unresolved));

  const result = {
    schema_version: 1,
    decision: 'HOLD_FOR_REVIEW',
    candidates: [],
    runtimeQualificationRequired: true,
    executionAuthorized: false,
    rebuildAuthorized: false,
    prAuthorized: false,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };

  if (!report.coverageComplete ||
      report.plan.unresolved.length > 0) {
    result.reason = 'INCOMPLETE_REMEDIATION_COVERAGE';
    return result;
  }

  if (report.plan.decision === 'MONITOR') {
    result.decision = 'MONITOR';
    result.runtimeQualificationRequired = false;
    return result;
  }

  if (report.plan.decision !==
      'ASSESS_REMEDIATION_CANDIDATES') {
    result.reason = 'NO_VERIFIED_CANDIDATE';
    return result;
  }

  for (const candidate of report.plan.packageCandidates) {
    const matches = assessment.assessments.filter(
      item => item.id === candidate.baseId
    );

    assert.equal(matches.length, 1);

    const record = matches[0];

    assert.equal(record.status, 'OFFICIAL_IMAGE_ASSESSED');

    const official = record.officialAssessment;

    assert.equal(official.reference, candidate.baseReference);
    assert.equal(official.platform, 'linux/arm64');
    assert.match(official.imageIdentity, /^sha256:[a-f0-9]{64}$/);
    assert.equal(official.packageModificationPerformed, false);
    assert.ok(Array.isArray(official.findings));
    assert.equal(official.findingCount, official.findings.length);

    assert.equal(
      official.publicationGate,
      official.findingCount === 0 ? 'PASS' : 'BLOCKED'
    );

    const targetedFindings = official.findings.filter(
      finding =>
        finding.package === candidate.packageName &&
        candidate.vulnerabilities.includes(finding.id)
    );

    let route = 'HOLD_FOR_REVIEW';

    if (official.findingCount === 0) {
      route = 'QUALIFY_OFFICIAL_IMAGE';
    } else if (targetedFindings.length > 0) {
      route = 'ASSESS_PACKAGE_REBUILD';
    }

    result.candidates.push({
      baseId: candidate.baseId,
      baseReference: candidate.baseReference,
      components: candidate.components,
      packageName: candidate.packageName,
      packageVersion: candidate.packageVersion,
      officialFindingCount: official.findingCount,
      targetedFindingCount: targetedFindings.length,
      route,
      materialInputsVerified: false,
      qualificationRequired: true
    });
  }

  result.decision = result.candidates.length > 0
    ? 'PREPARATION_ROUTED'
    : 'HOLD_FOR_REVIEW';

  return result;
}
