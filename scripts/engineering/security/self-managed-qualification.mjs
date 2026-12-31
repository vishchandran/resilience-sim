import assert from 'node:assert/strict';

export const QUALIFICATION_GATES = Object.freeze({
  Q1: Object.freeze([
    'pinned_source',
    'authenticated_inputs',
    'dependency_lock',
    'license_compliance'
  ]),
  Q2: Object.freeze([
    'arm64_build',
    'immutable_identity',
    'sbom',
    'provenance',
    'signature_verification'
  ]),
  Q3: Object.freeze([
    'existing_publication_policy'
  ]),
  Q4: Object.freeze([
    'component_regression'
  ]),
  Q5: Object.freeze([
    'integrated_regression',
    'resource_validation',
    'completed_wbs_regression'
  ]),
  Q6: Object.freeze([
    'owner_authorization',
    'controlled_publication_plan',
    'controlled_deployment_plan',
    'rollback_eligibility',
    'lifecycle_digest_promotion',
    'evidence_retention'
  ])
});

const digestPattern = /^sha256:[a-f0-9]{64}$/;

export function evaluateQualification({
  component,
  image_digest,
  evidence
}) {
  assert(
    typeof component === 'string' &&
    component.trim().length > 0
  );

  assert(
    typeof image_digest === 'string' &&
    digestPattern.test(image_digest)
  );

  assert(Array.isArray(evidence));

  const required = new Set(
    Object.values(QUALIFICATION_GATES).flat()
  );

  const records = new Map();

  for (const record of evidence) {
    assert(
      required.has(record.control),
      'Unknown qualification control'
    );

    assert(
      !records.has(record.control),
      'Duplicate qualification control'
    );

    assert.equal(record.component, component);
    assert.equal(record.image_digest, image_digest);

    assert(
      ['PASS', 'FAIL', 'PENDING'].includes(record.status),
      'Invalid evidence status'
    );

    assert(
      typeof record.evidence_sha256 === 'string' &&
      digestPattern.test(record.evidence_sha256),
      'Invalid evidence digest'
    );

    records.set(record.control, record);
  }

  const gates = [];

  for (const [gate, controls] of Object.entries(
    QUALIFICATION_GATES
  )) {
    const failed = controls.filter(
      control => records.get(control)?.status === 'FAIL'
    );

    const pending = controls.filter(
      control => !records.has(control) ||
      records.get(control).status === 'PENDING'
    );

    gates.push({
      gate,
      status: failed.length ? 'FAIL' :
        pending.length ? 'PENDING' : 'PASS',
      failed,
      pending
    });
  }

  const allDeclaredPass = gates.every(
    gate => gate.status === 'PASS'
  );

  return {
    component,
    image_digest,
    gates,
    declared_controls: records.size,
    required_controls: required.size,
    declared_gates_passed: gates.filter(
      gate => gate.status === 'PASS'
    ).length,
    disposition: gates.some(
      gate => gate.status === 'FAIL'
    ) ? 'BLOCKED' :
      allDeclaredPass ?
        'EVIDENCE_VERIFICATION_REQUIRED' : 'HOLD',
    evidence_authenticity_verified: false,
    qualification_complete: false,
    execution_authorized: false,
    publication_authorized: false,
    deployment_authorized: false,
    issue_closure_authorized: false
  };
}
