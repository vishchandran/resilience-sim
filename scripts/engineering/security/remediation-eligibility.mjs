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
