import assert from 'node:assert/strict';

export function assessPatchAttribution(input) {
  assert.equal(input.schema_version, 1);

  for (const field of [
    'qualificationPassed',
    'patchValidationPassed',
    'independentPatchIntegrityVerified',
    'materialInputsVerified',
    'affectedScopeVerified'
  ]) {
    assert.equal(typeof input[field], 'boolean');
  }

  for (const field of [
    'rebuildResolved',
    'patchResolved',
    'patchIntroduced'
  ]) {
    assert.ok(
      Number.isSafeInteger(input[field]) &&
      input[field] >= 0
    );
  }

  const reasons = [];

  if (!input.qualificationPassed) {
    reasons.push('QUALIFICATION_REQUIRED');
  }

  if (!input.patchValidationPassed) {
    reasons.push('PATCH_VALIDATION_REQUIRED');
  }

  if (!input.independentPatchIntegrityVerified) {
    reasons.push('PATCH_INTEGRITY_REQUIRED');
  }

  if (!input.materialInputsVerified) {
    reasons.push('REPRODUCIBLE_INPUTS_REQUIRED');
  }

  if (!input.affectedScopeVerified) {
    reasons.push('AFFECTED_SCOPE_VERIFICATION_REQUIRED');
  }

  if (input.patchResolved === 0) {
    reasons.push('NO_ADDITIONAL_PATCH_SECURITY_BENEFIT');
  }

  if (input.patchIntroduced > 0) {
    reasons.push('PATCH_INTRODUCES_VULNERABILITIES');
  }

  return {
    schema_version: 1,
    decision: reasons.length
      ? 'PATCH_REVIEW_REQUIRED'
      : 'PATCH_ATTRIBUTION_VERIFIED',
    attributionVerified: reasons.length === 0,
    rebuildResolved: input.rebuildResolved,
    patchResolved: input.patchResolved,
    patchIntroduced: input.patchIntroduced,
    reasons,
    humanApprovalRequired: true,
    prAuthorized: false,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };
}
