import test from 'node:test';
import assert from 'node:assert/strict';
import {
  resolveRegistrationTarget
} from '../../../scripts/engineering/security/resolve-registration-target.mjs';

function fixture() {
  return {
    finding: {
      exposure: [{ image: 'official-fixture' }]
    },
    catalogue: {
      'WBS-004.02': {
        id: 'WBS-004.02',
        date: '2027-01-08',
        status: 'Blocked',
        target: 'Before acceptance — Jan 8, 2027 [WBS-004.02]'
      },
      'R1-G3': {
        id: 'R1-G3',
        date: '2027-02-26',
        status: 'Pending',
        target: 'Before release authorization — Feb 26, 2027 [R1-G3]'
      }
    },
    associations: [{
      image: 'official-fixture',
      approved: true,
      productionExposure: false,
      targetIds: ['R1-G3', 'WBS-004.02']
    }]
  };
}

test('Earliest applicable milestone selected', () => {
  const result = resolveRegistrationTarget(fixture());
  assert.equal(result.disposition, 'TARGET_RESOLVED');
  assert.equal(result.targetId, 'WBS-004.02');
});

test('Self-managed image uses identical resolution rules', () => {
  const input = fixture();
  input.finding.exposure[0].image = 'self-managed-fixture';
  input.associations[0].image = 'self-managed-fixture';

  assert.equal(
    resolveRegistrationTarget(input).targetId,
    'WBS-004.02'
  );
});

test('Unmapped image requires owner review', () => {
  const input = fixture();
  input.associations = [];
  assert.equal(
    resolveRegistrationTarget(input).disposition,
    'OWNER_REVIEW_REQUIRED'
  );
});

test('Partially mapped finding cannot receive a target', () => {
  const input = fixture();
  input.finding.exposure.push({ image: 'unknown' });
  assert.equal(resolveRegistrationTarget(input).target, null);
});

test('Ambiguous mapping requires owner review', () => {
  const input = fixture();
  input.associations.push(input.associations[0]);
  assert.equal(resolveRegistrationTarget(input).target, null);
});

test('Unapproved mapping cannot assign a target', () => {
  const input = fixture();
  input.associations[0].approved = false;
  assert.equal(resolveRegistrationTarget(input).target, null);
});

test('Production exposure requires separate review', () => {
  const input = fixture();
  input.associations[0].productionExposure = true;
  assert.equal(resolveRegistrationTarget(input).target, null);
});

test('Unknown production exposure requires review', () => {
  const input = fixture();
  delete input.associations[0].productionExposure;
  assert.equal(resolveRegistrationTarget(input).target, null);
});

test('Missing target mapping requires review', () => {
  const input = fixture();
  input.associations[0].targetIds = [];
  assert.equal(resolveRegistrationTarget(input).target, null);
});

test('Obsolete gate cannot be selected', () => {
  const input = fixture();
  input.associations[0].targetIds = ['LIFE-G3'];
  assert.equal(resolveRegistrationTarget(input).target, null);
});

test('Completed milestone requires review', () => {
  const input = fixture();
  input.catalogue['WBS-004.02'].status = 'Complete';
  assert.equal(resolveRegistrationTarget(input).target, null);
});

test('Resolver grants no execution authorization', () => {
  const result = resolveRegistrationTarget(fixture());

  for (const key of [
    'writeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(result[key], false);
  }
});
