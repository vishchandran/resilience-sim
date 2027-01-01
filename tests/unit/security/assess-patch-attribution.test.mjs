import test from 'node:test';
import assert from 'node:assert/strict';

import {
  assessPatchAttribution
} from '../../../scripts/engineering/security/assess-patch-attribution.mjs';

function fixture() {
  return {
    schema_version: 1,
    qualificationPassed: true,
    patchValidationPassed: true,
    independentPatchIntegrityVerified: true,
    materialInputsVerified: true,
    affectedScopeVerified: true,
    rebuildResolved: 0,
    patchResolved: 4,
    patchIntroduced: 0
  };
}

test('Verified beneficial patch passes attribution', () => {
  assert.equal(
    assessPatchAttribution(fixture()).attributionVerified,
    true
  );
});

test('SQLite rebuild improvement is not attributed to patch', () => {
  const input = fixture();

  input.rebuildResolved = 4;
  input.patchResolved = 0;

  const result = assessPatchAttribution(input);

  assert.equal(result.attributionVerified, false);

  assert.ok(result.reasons.includes(
    'NO_ADDITIONAL_PATCH_SECURITY_BENEFIT'
  ));
});

for (const field of [
  'qualificationPassed',
  'patchValidationPassed',
  'independentPatchIntegrityVerified',
  'materialInputsVerified',
  'affectedScopeVerified'
]) {
  test(`Missing ${field} prevents attribution`, () => {
    const input = fixture();
    input[field] = false;

    assert.equal(
      assessPatchAttribution(input).attributionVerified,
      false
    );
  });
}

test('Introduced findings prevent attribution', () => {
  const input = fixture();
  input.patchIntroduced = 1;

  assert.equal(
    assessPatchAttribution(input).attributionVerified,
    false
  );
});

test('Attribution cannot authorize PR or release', () => {
  const result = assessPatchAttribution(fixture());

  for (const field of [
    'prAuthorized',
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(result[field], false);
  }
});
