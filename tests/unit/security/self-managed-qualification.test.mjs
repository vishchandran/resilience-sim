import test from 'node:test';
import assert from 'node:assert/strict';

import {
  QUALIFICATION_GATES,
  evaluateQualification
} from '../../../scripts/engineering/security/self-managed-qualification.mjs';

const digest = 'sha256:' + 'a'.repeat(64);

function fixture() {
  return {
    component: 'loki',
    image_digest: digest,
    evidence: Object.values(
      QUALIFICATION_GATES
    ).flat().map(control => ({
      control,
      component: 'loki',
      image_digest: digest,
      status: 'PASS',
      evidence_sha256: 'sha256:' + 'b'.repeat(64)
    }))
  };
}

test('evaluates all six declared gates', () => {
  const result = evaluateQualification(fixture());

  assert.equal(result.declared_gates_passed, 6);
  assert.equal(
    result.disposition,
    'EVIDENCE_VERIFICATION_REQUIRED'
  );
});

test('declared PASS grants no permissions', () => {
  const result = evaluateQualification(fixture());

  assert.equal(result.qualification_complete, false);
  assert.equal(result.evidence_authenticity_verified, false);

  for (const [key, value] of Object.entries(result)) {
    if (key.endsWith('_authorized')) {
      assert.equal(value, false);
    }
  }
});

test('empty evidence holds all gates', () => {
  const f = fixture();
  f.evidence = [];

  const result = evaluateQualification(f);

  assert.equal(result.disposition, 'HOLD');
  assert.equal(result.declared_gates_passed, 0);
});

test('missing evidence holds qualification', () => {
  const f = fixture();
  f.evidence.pop();

  assert.equal(
    evaluateQualification(f).disposition, 'HOLD'
  );
});

test('pending evidence holds qualification', () => {
  const f = fixture();
  f.evidence[0].status = 'PENDING';

  assert.equal(
    evaluateQualification(f).disposition, 'HOLD'
  );
});

for (const [gate, controls] of Object.entries(
  QUALIFICATION_GATES
)) {
  test(`${gate} failure blocks qualification`, () => {
    const f = fixture();

    f.evidence.find(
      item => item.control === controls[0]
    ).status = 'FAIL';

    const result = evaluateQualification(f);

    assert.equal(result.disposition, 'BLOCKED');
    assert.equal(
      result.gates.find(item => item.gate === gate).status,
      'FAIL'
    );
  });
}

const mutations = [
  ['duplicate evidence', f =>
    f.evidence.push(f.evidence[0])],
  ['unknown control', f =>
    f.evidence[0].control = 'unknown'],
  ['wrong component', f =>
    f.evidence[0].component = 'grafana'],
  ['wrong image digest', f =>
    f.evidence[0].image_digest =
      'sha256:' + 'c'.repeat(64)],
  ['invalid evidence digest', f =>
    f.evidence[0].evidence_sha256 = 'invalid'],
  ['invalid evidence status', f =>
    f.evidence[0].status = 'APPROVED'],
  ['mutable image identity', f =>
    f.image_digest = 'latest']
];

for (const [name, mutate] of mutations) {
  test(`rejects ${name}`, () => {
    const f = fixture();
    mutate(f);

    assert.throws(() => evaluateQualification(f));
  });
}
