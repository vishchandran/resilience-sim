import fs from 'node:fs';
import assert from 'node:assert/strict';

const directory = 'security-reports';

const report = JSON.parse(
  fs.readFileSync(
    `${directory}/remediation-assessment.json`
  )
);

assert.equal(report.schema_version, 1);
assert.ok(report.assessments.length > 0);

function decide(item) {
  if (item.status === 'NO_UPDATE_DETECTED') {
    return 'MONITOR';
  }

  if (item.status !== 'ASSESSED') {
    return 'ASSESSMENT_FAILED';
  }

  for (const field of [
    'resolved', 'remaining', 'introduced'
  ]) {
    assert.ok(Array.isArray(item[field]));
  }

  assert.ok(
    ['PASS', 'BLOCKED'].includes(item.publicationGate)
  );

  if (item.introduced.length > 0) {
    return 'HOLD_FOR_REVIEW';
  }

  if (item.resolved.length === 0) {
    return 'MONITOR';
  }

  if (item.publicationGate === 'PASS') {
    assert.equal(item.remaining.length, 0);
    return 'PROPOSE_COMPLIANT_UPDATE';
  }

  return 'PROPOSE_PARTIAL_REMEDIATION';
}

const decisions = report.assessments.map(item => ({
  id: item.id,
  decision: decide(item),
  upstream: item.upstream || null,
  resolvedFindings: item.resolved?.length || 0,
  remainingFindings: item.remaining?.length ?? null,
  introducedFindings: item.introduced?.length ?? null,
  publicationGate: item.publicationGate || 'UNKNOWN',
  regressionRequired: true,
  humanApprovalRequired: true,
  publicationAuthorized: false,
  issueClosureAuthorized: false
}));

fs.writeFileSync(
  `${directory}/remediation-decisions.json`,
  JSON.stringify({
    schema_version: 1,
    evaluated_at: new Date().toISOString(),
    decisions
  }, null, 2) + '\n'
);

for (const item of decisions) {
  console.log(
    `${item.id}: ${item.decision}`
  );
  console.log(
    `  Resolved findings: ${item.resolvedFindings}`
  );
  console.log(
    `  Publication gate: ${item.publicationGate}`
  );
  console.log(
    `  Publication authorized: ${item.publicationAuthorized}`
  );
  console.log(
    `  Issue closure authorized: ${item.issueClosureAuthorized}`
  );
}

if (decisions.some(
  item => item.decision === 'ASSESSMENT_FAILED'
)) {
  process.exitCode = 1;
} else {
  console.log('PASS: Remediation decisions generated');
}
