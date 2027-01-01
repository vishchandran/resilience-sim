import fs from 'node:fs';
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';

export function evaluate(evidence) {
  const result = {
    schema_version: 1,
    decision: 'VALIDATION_FAILED',
    reasons: [],
    prAuthorized: false,
    humanApprovalRequired: true,
    publicationAuthorized: false,
    issueClosureAuthorized: false
  };

  if (!evidence || evidence.schema_version !== 1) {
    result.reasons.push('Invalid evidence schema');
    return result;
  }

  if (evidence.decision === 'VALIDATION_FAILED') {
    result.reasons.push('Remediation execution failed');
    return result;
  }

  if (evidence.decision === 'MONITOR' ||
      evidence.decision === 'MONITOR_NO_ADDITIONAL_BENEFIT') {
    result.decision = 'MONITOR';
    result.reasons.push('No verified additional security benefit');
    return result;
  }

  if (evidence.decision === 'HOLD_FOR_REVIEW') {
    result.decision = 'HOLD_FOR_REVIEW';
    result.reasons.push('Manual security review required');
    return result;
  }

  if (evidence.decision !== 'PROPOSE_RUNTIME_REMEDIATION') {
    result.reasons.push('Unsupported remediation decision');
    return result;
  }

  if (!Array.isArray(evidence.results) ||
      evidence.results.length === 0) {
    result.reasons.push('Runtime comparison evidence missing');
    return result;
  }

  const expected = [
    'reference-service',
    'python-runtime',
    'validation-probe',
    'postgresql'
  ];

  const names = evidence.results.map(item => item.image);

  if (names.length !== expected.length ||
      !expected.every(name => names.includes(name))) {
    result.reasons.push('Required image coverage incomplete');
    return result;
  }

  for (const item of evidence.results) {
    const valid = [
      item.baseline,
      item.candidate,
      item.resolved,
      item.introduced
    ].every(value =>
      Number.isInteger(value) && value >= 0
    );

    if (!valid ||
        item.baseline - item.resolved + item.introduced
          !== item.candidate) {
      result.reasons.push('Invalid vulnerability comparison');
      return result;
    }

    if (item.publicationGate !==
        (item.candidate === 0 ? 'PASS' : 'BLOCKED')) {
      result.reasons.push('Inconsistent publication gate evidence');
      return result;
    }
  }

  if (evidence.results.some(item => item.introduced > 0)) {
    result.decision = 'HOLD_FOR_REVIEW';
    result.reasons.push('New vulnerabilities introduced');
    return result;
  }

  if (!evidence.results.some(item => item.resolved > 0)) {
    result.decision = 'MONITOR';
    result.reasons.push('No runtime vulnerabilities resolved');
    return result;
  }

  const required = [
    'runtimeValidation',
    'functionalRegression',
    'databaseValidation',
    'publishedImageComparison',
    'configurationValidation',
    'executionCleanup'
  ];

  for (const key of required) {
    if (evidence[key] !== 'PASS') {
      result.reasons.push(`${key}: not validated`);
    }
  }

  if (evidence.fullFunctionalRegressionRequired !== false) {
    result.reasons.push('Functional regression remains outstanding');
  }

  if (result.reasons.length > 0) {
    return result;
  }

  result.decision = 'ELIGIBLE_FOR_REMEDIATION_PR';
  result.prAuthorized = true;
  result.reasons.push(
    'Security improvement and required validations passed'
  );

  return result;
}

function main() {
  const input = process.argv[2];
  const output = process.argv[3];

  assert.ok(input, 'Input evidence required');
  assert.ok(output, 'Output path required');

  fs.rmSync(output, { force: true });

  let result;

  try {
    const evidence = JSON.parse(
      fs.readFileSync(input, 'utf8')
    );

    result = evaluate(evidence);

  } catch (error) {
    result = {
      schema_version: 1,
      decision: 'VALIDATION_FAILED',
      reasons: [error.message],
      prAuthorized: false,
      humanApprovalRequired: true,
      publicationAuthorized: false,
      issueClosureAuthorized: false
    };
  }

  fs.writeFileSync(
    output,
    JSON.stringify(result, null, 2) + '\n'
  );

  console.log(JSON.stringify(result, null, 2));

  if (result.decision === 'VALIDATION_FAILED') {
    process.exitCode = 1;
  }
}

if (process.argv[1] &&
    import.meta.url === pathToFileURL(process.argv[1]).href) {
  main();
}

export function evaluateScopedEligibility(evidence) {
  const result = {
    schema_version: 1,
    decision: 'HOLD_FOR_REVIEW',
    reasons: [],
    coverageValidated: false,
    engineeringQualificationPassed: false,
    prAuthorized: false,
    humanApprovalRequired: true,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };

  const reject = reason => {
    result.reasons.push(reason);
    return result;
  };

  if (!evidence ||
      evidence.schema_version !== 1 ||
      evidence.platform !== 'linux/arm64') {
    return reject('Invalid scoped evidence schema');
  }

  const expected = [
    'python-runtime',
    'reference-service',
    'validation-probe',
    'postgresql'
  ];

  const validIdentity = value =>
    typeof value === 'string' &&
    /^sha256:[a-f0-9]{64}$/.test(value);

  const coverage = evidence.coverage;
  const affected = evidence.affectedComponents;

  if (!Array.isArray(coverage) ||
      coverage.length !== expected.length ||
      coverage.some(item => !item || typeof item !== 'object') ||
      new Set(coverage.map(item => item.component)).size !==
        expected.length ||
      !expected.every(name =>
        coverage.some(item => item.component === name))) {
    return reject('Required managed image coverage incomplete');
  }

  if (!Array.isArray(affected) ||
      affected.length === 0 ||
      new Set(affected).size !== affected.length ||
      !affected.every(name => expected.includes(name))) {
    return reject('Invalid affected component scope');
  }

  for (const item of coverage) {
    if (!validIdentity(item.identity)) {
      return reject(`Invalid identity: ${item.component}`);
    }

    if (item.scanVerified !== true ||
        item.findings !== 0) {
      return reject(`Security evidence incomplete: ${item.component}`);
    }

    if (affected.includes(item.component)) {
      if (item.disposition !== 'AFFECTED_QUALIFIED' ||
          item.candidateIdentityVerified !== true ||
          item.functionalRegression !== 'PASS') {
        return reject(`Affected qualification incomplete: ${item.component}`);
      }
    } else if (item.component === 'postgresql') {
      if (item.disposition !== 'REGRESSION_DEPENDENCY' ||
          item.dependencyIdentityVerified !== true ||
          item.functionalRegression !== 'PASS') {
        return reject('PostgreSQL dependency qualification incomplete');
      }
    } else {
      if (item.disposition !== 'RETAINED_UNCHANGED' ||
          item.unchangedIdentityVerified !== true ||
          item.buildDefinitionUnchanged !== true) {
        return reject(`Retained image verification incomplete: ${item.component}`);
      }
    }
  }

  result.coverageValidated = true;

  for (const key of [
    'securityQualification',
    'targetedVulnerabilityVerification',
    'candidateBoundFunctionalRegression',
    'applicationRegression',
    'integrationRegression',
    'cleanupVerification'
  ]) {
    if (evidence[key] !== 'PASS') {
      result.reasons.push(`${key}: not validated`);
    }
  }

  if (result.reasons.length > 0) {
    return result;
  }

  result.engineeringQualificationPassed = true;

  for (const key of [
    'currentScanVerified',
    'fullUpgradeInputsPinned',
    'repositorySnapshotVerified',
    'durableAvailabilityVerified',
    'materialBuildDefinitionVerified',
    'sourcePatchVerified',
    'attemptHistoryVerified',
    'duplicatePRCheckPassed'
  ]) {
    if (evidence[key] !== true) {
      result.reasons.push(`${key}: not verified`);
    }
  }

  if (result.reasons.length === 0) {
    result.decision = 'SCOPED_QUALIFICATION_READY_FOR_PR_REVIEW';
    result.reasons.push(
      'Controlled execution authorization remains mandatory'
    );
  }

  return result;
}
