import test from 'node:test';
import assert from 'node:assert/strict';

import {
  parsePackageUpdate,
  planOperationalRemediation
} from '../../../scripts/engineering/security/plan-operational-remediation.mjs';

const digest = character => `sha256:${character.repeat(64)}`;

function fixture() {
  return {
    schema_version: 1,
    platform: 'linux/arm64',
    discovery: {
      schema_version: 1,
      platform: 'linux/arm64',
      results: [{
        id: 'python',
        reference: `python:3.12-alpine@${digest('a')}`,
        approvedDigest: digest('a'),
        upstreamDigest: digest('b'),
        imageUpdateAvailable: true,
        status: 'CHECKED',
        packageUpdates: [
          'example-libs-1.2.3-r0 < 1.2.3-r2',
          'unrelated-libs-2.0-r0 < 2.0-r1'
        ]
      }]
    },
    findings: [{
      component: 'python-runtime',
      imageIdentity: digest('c'),
      vulnerabilityId: 'CVE-2026-12345',
      packageName: 'example-libs',
      installedVersion: '1.2.3-r1',
      fixedVersion: '1.2.3-r2'
    }]
  };
}

test('Parses hyphenated package names', () => {
  assert.deepEqual(
    parsePackageUpdate('example-libs-1.2.3-r0 < 1.2.3-r2'),
    {
      name: 'example-libs',
      installedVersion: '1.2.3-r0',
      availableVersion: '1.2.3-r2'
    }
  );
});

test('Malformed update rejected', () => {
  assert.throws(() => parsePackageUpdate('invalid'));
});

test('Selects security-relevant package only', () => {
  const result = planOperationalRemediation(fixture());
  assert.equal(result.packageCandidates.length, 1);
  assert.equal(result.packageCandidates[0].packageName, 'example-libs');
});

test('Official upstream assessment precedes package acquisition', () => {
  const result = planOperationalRemediation(fixture());
  assert.equal(
    result.packageCandidates[0].officialImageAssessmentRequired,
    true
  );
});

test('Uses discovered immutable upstream digest', () => {
  const result = planOperationalRemediation(fixture());
  assert.equal(
    result.packageCandidates[0].baseReference,
    `python:3.12-alpine@${digest('b')}`
  );
});

test('No findings means no remediation', () => {
  const input = fixture();
  input.findings = [];
  assert.equal(planOperationalRemediation(input).decision, 'MONITOR');
});

test('Unavailable patch produces hold', () => {
  const input = fixture();
  input.findings[0].fixedVersion = '1.2.3-r9';
  assert.equal(
    planOperationalRemediation(input).decision,
    'HOLD_NO_VERIFIED_PATCH_CANDIDATE'
  );
});

test('Duplicate findings do not create duplicate candidates', () => {
  const input = fixture();
  input.findings.push({ ...input.findings[0] });
  const result = planOperationalRemediation(input);
  assert.equal(result.uniqueFindingRecords, 1);
  assert.equal(result.packageCandidates.length, 1);
});

test('Shared package retains both affected runtime identities', () => {
  const input = fixture();

  input.findings.push({
    ...input.findings[0],
    component: 'reference-service',
    imageIdentity: digest('d')
  });

  const result = planOperationalRemediation(input);

  assert.equal(result.packageCandidates.length, 1);
  assert.equal(result.packageCandidates[0].affectedImageIdentities.length, 2);

  assert.deepEqual(result.affectedComponents, [
    'python-runtime',
    'reference-service'
  ]);
});

test('Unrelated images excluded', () => {
  const result = planOperationalRemediation(fixture());
  assert.deepEqual(result.affectedComponents, ['python-runtime']);
});

test('Unknown component rejected', () => {
  const input = fixture();
  input.findings[0].component = 'unknown';
  assert.throws(() => planOperationalRemediation(input));
});

test('Mutable upstream identity rejected', () => {
  const input = fixture();
  input.discovery.results[0].upstreamDigest = 'latest';
  assert.throws(() => planOperationalRemediation(input));
});

test('Missing fixed version remains unresolved', () => {
  const input = fixture();
  input.findings[0].fixedVersion = '';
  assert.equal(planOperationalRemediation(input).unresolved.length, 1);
});

test('Planning cannot authorize execution or release', () => {
  const result = planOperationalRemediation(fixture());

  for (const field of [
    'executionAuthorized',
    'rebuildAuthorized',
    'prAuthorized',
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(result[field], false);
  }
});
