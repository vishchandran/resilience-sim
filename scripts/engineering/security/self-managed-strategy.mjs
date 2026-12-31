import assert from 'node:assert/strict';

const ADAPTERS = [
  'source_rebuild',
  'derived_image',
  'artifact_replacement'
];

const REQUIRED_CONTROLS = [
  'pinned_source_required',
  'authenticated_inputs_required',
  'dependency_lock_required',
  'sbom_required',
  'provenance_required',
  'license_compliance_required',
  'existing_publication_policy_required',
  'component_regression_required',
  'integrated_regression_required',
  'resource_validation_required',
  'rollback_eligibility_required',
  'completed_wbs_regression_required',
  'same_approved_digest_required'
];

const PROHIBITED_AUTHORIZATIONS = [
  'automatic_remediation',
  'automatic_merge',
  'publication',
  'deployment',
  'issue_closure',
  'risk_acceptance'
];

const nonempty = value =>
  typeof value === 'string' && value.trim().length > 0;

const immutableReference = value =>
  typeof value === 'string' &&
  /^[^\s@]+@sha256:[a-f0-9]{64}$/.test(value);

export function validateSelfManagedConfig(config) {
  assert(config && typeof config === 'object');
  assert.equal(config.schema_version, 1);
  assert.equal(config.platform, 'linux/arm64');
  assert.equal(typeof config.enabled, 'boolean');

  assert.deepEqual(
    [...config.supported_adapters].sort(),
    [...ADAPTERS].sort()
  );

  assert.equal(config.strategy.official_image_preferred, true);
  assert.equal(
    config.strategy.self_managed_requires_explicit_approval,
    true
  );
  assert.equal(
    config.strategy.automatic_official_transition,
    false
  );

  for (const control of REQUIRED_CONTROLS) {
    assert.equal(config.controls[control], true, control);
  }

  for (const key of PROHIBITED_AUTHORIZATIONS) {
    assert.equal(config.authorization[key], false, key);
  }

  for (const key of [
    'continuous_monitoring_required',
    'official_release_monitoring_required',
    'transition_requalification_required'
  ]) {
    assert.equal(config.maintenance[key], true, key);
  }

  assert(Array.isArray(config.candidates));
  assert(config.candidates.length > 0);

  const seen = new Set();

  for (const candidate of config.candidates) {
    assert(nonempty(candidate.id));
    assert(!seen.has(candidate.id), 'Duplicate candidate');
    seen.add(candidate.id);

    assert(nonempty(candidate.official_candidate_id));
    assert(nonempty(candidate.upstream_repository));
    assert(nonempty(candidate.upstream_version));
    assert(/^[a-f0-9]{40}$/.test(candidate.source_commit));
    assert(immutableReference(
      candidate.official_baseline_reference
    ));

    assert.equal(typeof candidate.enabled, 'boolean');
    assert(Array.isArray(candidate.adapters));
    assert(candidate.adapters.length > 0);

    assert.equal(
      new Set(candidate.adapters).size,
      candidate.adapters.length
    );

    assert(candidate.adapters.every(
      adapter => ADAPTERS.includes(adapter)
    ));

    assert(['pending', 'locked'].includes(
      candidate.build_inputs.status
    ));

    if (candidate.build_inputs.status === 'locked') {
      assert(nonempty(candidate.build_inputs.lock_file));
    } else {
      assert.equal(candidate.build_inputs.lock_file, null);
    }

    assert(['pending', 'qualified', 'blocked'].includes(
      candidate.qualification.status
    ));

    if (candidate.qualification.status === 'qualified') {
      assert(/^sha256:[a-f0-9]{64}$/.test(
        candidate.qualification.approved_digest
      ));
    } else {
      assert.equal(
        candidate.qualification.approved_digest,
        null
      );
    }

    if (candidate.adapters.includes('artifact_replacement')) {
      const artifact = candidate.artifact_replacement;
      assert(artifact);
      assert.equal(
        artifact.signature_verification_required, true
      );
      assert(Array.isArray(artifact.required_targets));
      assert(artifact.required_targets.length > 0);
      assert(artifact.required_targets.every(nonempty));
      assert.equal(
        new Set(artifact.required_targets).size,
        artifact.required_targets.length
      );
    }
  }

  return true;
}

export function selectRemediationStrategy(config, context) {
  validateSelfManagedConfig(config);

  const decision = (strategy, reason) => ({
    strategy,
    reason,
    execution_authorized: false,
    publication_authorized: false,
    deployment_authorized: false,
    issue_closure_authorized: false
  });

  const candidate = config.candidates.find(
    item => item.id === context.candidate_id
  );

  if (!candidate) {
    return decision('HOLD', 'UNKNOWN_CANDIDATE');
  }

  if (context.official_status === 'QUALIFIED') {
    return decision(
      'OFFICIAL_PREFERRED', 'OFFICIAL_QUALIFIED'
    );
  }

  if (context.official_status !== 'POLICY_BLOCKED') {
    return decision('HOLD', 'OFFICIAL_ASSESSMENT_UNRESOLVED');
  }

  if (!config.enabled || !candidate.enabled) {
    return decision('HOLD', 'SELF_MANAGED_DISABLED');
  }

  if (context.explicit_approval_verified !== true) {
    return decision('HOLD', 'APPROVAL_REQUIRED');
  }

  if (candidate.build_inputs.status !== 'locked' ||
      context.build_lock_verified !== true) {
    return decision('HOLD', 'BUILD_INPUTS_UNVERIFIED');
  }

  return decision(
    'SELF_MANAGED_ELIGIBLE',
    'SEPARATE_EXECUTION_AUTHORIZATION_REQUIRED'
  );
}
