import test from 'node:test';
import assert from 'node:assert/strict';

import {
  selectRemediation
} from '../../../scripts/engineering/security/select-remediation.mjs';

function candidate(strategy, overrides = {}) {
  return {
    strategy,
    resolved: 2,
    remaining: 0,
    introduced: 0,
    identityVerified: true,
    inputsPinned: true,
    licenseVerified: true,
    compatible: true,
    ...overrides
  };
}

function input(candidates = [], overrides = {}) {
  return {
    schema_version: 1,
    platform: 'linux/arm64',
    component: 'python-runtime',
    findings: 2,
    selfManagedEnabled: false,
    candidates,
    ...overrides
  };
}

test('no findings: monitor', () => {
  assert.equal(
    selectRemediation(input([], { findings: 0 })).decision,
    'MONITOR'
  );
});

test('official image takes precedence', () => {
  const result = selectRemediation(input([
    candidate('PACKAGE_REBUILD'),
    candidate('OFFICIAL_IMAGE')
  ]));

  assert.equal(result.decision, 'OFFICIAL_IMAGE');
});

test('verified package rebuild selected', () => {
  assert.equal(
    selectRemediation(input([
      candidate('PACKAGE_REBUILD')
    ])).decision,
    'PACKAGE_REBUILD'
  );
});

test('noncompliant official image does not prevent fallback', () => {
  assert.equal(
    selectRemediation(input([
      candidate('OFFICIAL_IMAGE', {
        resolved: 1,
        remaining: 1
      }),
      candidate('PACKAGE_REBUILD')
    ])).decision,
    'PACKAGE_REBUILD'
  );
});

test('self-managed fallback disabled by default', () => {
  assert.equal(
    selectRemediation(input([
      candidate('SELF_MANAGED')
    ])).decision,
    'HOLD_FOR_REVIEW'
  );
});

test('eligible self-managed selection requires enablement', () => {
  assert.equal(
    selectRemediation(input([
      candidate('SELF_MANAGED')
    ], { selfManagedEnabled: true })).decision,
    'SELF_MANAGED'
  );
});

test('official remediation preferred over self-managed', () => {
  assert.equal(
    selectRemediation(input([
      candidate('SELF_MANAGED'),
      candidate('OFFICIAL_IMAGE')
    ], { selfManagedEnabled: true })).decision,
    'OFFICIAL_IMAGE'
  );
});

test('introduced vulnerabilities block candidate', () => {
  assert.equal(
    selectRemediation(input([
      candidate('PACKAGE_REBUILD', {
        introduced: 1,
        remaining: 1
      })
    ])).decision,
    'HOLD_FOR_REVIEW'
  );
});

for (const field of [
  'identityVerified',
  'inputsPinned',
  'licenseVerified',
  'compatible'
]) {
  test(`unverified ${field} blocks candidate`, () => {
    assert.equal(
      selectRemediation(input([
        candidate('OFFICIAL_IMAGE', {
          [field]: false
        })
      ])).decision,
      'HOLD_FOR_REVIEW'
    );
  });
}

test('partial remediation remains under review', () => {
  assert.equal(
    selectRemediation(input([
      candidate('PACKAGE_REBUILD', {
        resolved: 1,
        remaining: 1
      })
    ])).decision,
    'HOLD_FOR_REVIEW'
  );
});

test('duplicate strategies rejected', () => {
  assert.throws(() => selectRemediation(input([
    candidate('OFFICIAL_IMAGE'),
    candidate('OFFICIAL_IMAGE')
  ])));
});

test('inconsistent finding counts rejected', () => {
  assert.throws(() => selectRemediation(input([
    candidate('PACKAGE_REBUILD', {
      remaining: 1
    })
  ])));
});

test('unsupported platform rejected', () => {
  assert.throws(() => selectRemediation(input([], {
    platform: 'linux/amd64'
  })));
});

test('selection never authorizes release or writes', () => {
  const result = selectRemediation(input([
    candidate('OFFICIAL_IMAGE')
  ]));

  for (const field of [
    'prAuthorized',
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(result[field], false);
  }

  assert.equal(result.humanApprovalRequired, true);
  assert.equal(result.qualificationRequired, true);
});
