import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import {
  validateSelfManagedConfig,
  selectRemediationStrategy
} from '../../../scripts/engineering/security/self-managed-strategy.mjs';

const fixture = () => JSON.parse(readFileSync(
  new URL(
    '../../../config/security/self-managed-remediation.json',
    import.meta.url
  ),
  'utf8'
));

const context = overrides => ({
  candidate_id: 'loki',
  official_status: 'POLICY_BLOCKED',
  explicit_approval_verified: true,
  build_lock_verified: true,
  ...overrides
});

function enabled() {
  const config = fixture();
  config.enabled = true;
  const candidate = config.candidates.find(c => c.id === 'loki');
  candidate.enabled = true;
  candidate.build_inputs = {
    status: 'locked',
    lock_file: 'test-fixture-lock.json'
  };
  return config;
}

test('repository configuration validates', () => {
  assert.equal(validateSelfManagedConfig(fixture()), true);
});

test('official qualified image remains preferred', () => {
  assert.equal(
    selectRemediationStrategy(
      fixture(), context({ official_status: 'QUALIFIED' })
    ).strategy,
    'OFFICIAL_PREFERRED'
  );
});

for (const status of [
  'PENDING', 'ERROR', 'UNKNOWN', undefined
]) {
  test(`unresolved official status holds: ${status}`, () => {
    assert.equal(
      selectRemediationStrategy(
        enabled(), context({ official_status: status })
      ).strategy,
      'HOLD'
    );
  });
}

test('unknown candidate holds', () => {
  assert.equal(
    selectRemediationStrategy(
      fixture(), context({ candidate_id: 'unknown' })
    ).strategy,
    'HOLD'
  );
});

test('disabled configuration holds', () => {
  assert.equal(
    selectRemediationStrategy(fixture(), context()).reason,
    'SELF_MANAGED_DISABLED'
  );
});

test('disabled component holds', () => {
  const config = enabled();
  config.candidates.find(c => c.id === 'loki').enabled = false;
  assert.equal(
    selectRemediationStrategy(config, context()).reason,
    'SELF_MANAGED_DISABLED'
  );
});

test('missing explicit approval holds', () => {
  assert.equal(
    selectRemediationStrategy(
      enabled(), context({ explicit_approval_verified: false })
    ).reason,
    'APPROVAL_REQUIRED'
  );
});

test('unverified build lock holds', () => {
  assert.equal(
    selectRemediationStrategy(
      enabled(), context({ build_lock_verified: false })
    ).reason,
    'BUILD_INPUTS_UNVERIFIED'
  );
});

test('pending build inputs hold', () => {
  const config = enabled();
  config.candidates.find(c => c.id === 'loki').build_inputs = {
    status: 'pending', lock_file: null
  };
  assert.equal(
    selectRemediationStrategy(config, context()).reason,
    'BUILD_INPUTS_UNVERIFIED'
  );
});

test('eligible strategy grants no execution permissions', () => {
  const result = selectRemediationStrategy(enabled(), context());
  assert.equal(result.strategy, 'SELF_MANAGED_ELIGIBLE');
  for (const [key, value] of Object.entries(result)) {
    if (key.endsWith('_authorized')) {
      assert.equal(value, false);
    }
  }
});

const mutations = [
  ['invalid platform', c => c.platform = 'linux/amd64'],
  ['invalid source commit', c => c.candidates[0].source_commit = 'main'],
  ['mutable baseline', c => c.candidates[0].official_baseline_reference = 'image:latest'],
  ['unknown adapter', c => c.candidates[0].adapters = ['unknown']],
  ['duplicate candidate', c => c.candidates.push(c.candidates[0])],
  ['disabled release gate', c => c.controls.existing_publication_policy_required = false],
  ['disabled SBOM', c => c.controls.sbom_required = false],
  ['automatic publication', c => c.authorization.publication = true],
  ['automatic deployment', c => c.authorization.deployment = true],
  ['automatic transition', c => c.strategy.automatic_official_transition = true],
  ['disabled plugin verification', c => {
    c.candidates.find(x => x.id === 'grafana')
      .artifact_replacement.signature_verification_required = false;
  }],
  ['locked inputs without lock file', c => {
    c.candidates[0].build_inputs.status = 'locked';
    c.candidates[0].build_inputs.lock_file = null;
  }]
];

for (const [name, mutate] of mutations) {
  test(`rejects ${name}`, () => {
    const config = fixture();
    mutate(config);
    assert.throws(() => validateSelfManagedConfig(config));
  });
}
