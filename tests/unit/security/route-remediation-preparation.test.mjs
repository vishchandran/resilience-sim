import test from 'node:test';
import assert from 'node:assert/strict';

import {
  routeRemediationPreparation
} from '../../../scripts/engineering/security/select-remediation.mjs';

const digest = `sha256:${'a'.repeat(64)}`;
const reference = `python:3.12-alpine@${digest}`;

function inputs(findings = []) {
  return [
    {
      schema_version: 1,
      coverageComplete: true,
      plan: {
        decision: 'ASSESS_REMEDIATION_CANDIDATES',
        unresolved: [],
        packageCandidates: [{
          baseId: 'python',
          baseReference: reference,
          components: ['python-runtime'],
          packageName: 'example-package',
          packageVersion: '1.0-r2',
          vulnerabilities: ['CVE-2026-12345']
        }]
      }
    },
    {
      schema_version: 1,
      assessmentMode: 'OFFICIAL_ONLY',
      assessments: [{
        id: 'python',
        status: 'OFFICIAL_IMAGE_ASSESSED',
        officialAssessment: {
          reference,
          platform: 'linux/arm64',
          imageIdentity: digest,
          packageModificationPerformed: false,
          findings,
          findingCount: findings.length,
          publicationGate: findings.length ? 'BLOCKED' : 'PASS'
        }
      }]
    }
  ];
}

test('Clean official image preferred', () => {
  const result = routeRemediationPreparation(...inputs());

  assert.equal(
    result.candidates[0].route,
    'QUALIFY_OFFICIAL_IMAGE'
  );

  assert.equal(result.rebuildAuthorized, false);
});

test('Remaining targeted vulnerability routes to package assessment', () => {
  const result = routeRemediationPreparation(...inputs([{
    id: 'CVE-2026-12345',
    package: 'example-package'
  }]));

  assert.equal(
    result.candidates[0].route,
    'ASSESS_PACKAGE_REBUILD'
  );

  assert.equal(result.prAuthorized, false);
});

test('Unrelated findings require review', () => {
  const result = routeRemediationPreparation(...inputs([{
    id: 'CVE-2026-99999',
    package: 'another-package'
  }]));

  assert.equal(result.candidates[0].route, 'HOLD_FOR_REVIEW');
});

test('Incomplete coverage blocks routing', () => {
  const [report, assessment] = inputs();

  report.coverageComplete = false;

  assert.equal(
    routeRemediationPreparation(report, assessment).decision,
    'HOLD_FOR_REVIEW'
  );
});

test('Mismatched official reference rejected', () => {
  const [report, assessment] = inputs();

  assessment.assessments[0].officialAssessment.reference =
    'python:latest';

  assert.throws(() =>
    routeRemediationPreparation(report, assessment)
  );
});

test('Modified official image rejected', () => {
  const [report, assessment] = inputs();

  assessment.assessments[0]
    .officialAssessment.packageModificationPerformed = true;

  assert.throws(() =>
    routeRemediationPreparation(report, assessment)
  );
});

test('Routing cannot authorize repository or runtime operations', () => {
  const result = routeRemediationPreparation(...inputs());

  for (const key of [
    'executionAuthorized',
    'rebuildAuthorized',
    'prAuthorized',
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(result[key], false);
  }
});
