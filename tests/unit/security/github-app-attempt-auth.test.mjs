import test from 'node:test';
import assert from 'node:assert/strict';

import {
  tokenPermissions,
  validatePermissions,
  createInstallationToken
} from '../../../scripts/engineering/security/github-app-auth.mjs';

const restricted = {
  issues: 'write',
  metadata: 'read'
};

test('Default token permissions remain unchanged', () => {
  assert.deepEqual(tokenPermissions(), {
    contents: 'write',
    issues: 'write',
    pull_requests: 'write'
  });
});

test('Attempt registration requests only issue writes', () => {
  assert.deepEqual(
    tokenPermissions('attempt-registration'),
    {issues: 'write'}
  );
});

test('Restricted token accepts mandatory metadata read', () => {
  assert.equal(
    validatePermissions(restricted, 'attempt-registration'),
    true
  );
});

for (const permission of [
  'contents',
  'pull_requests',
  'actions',
  'packages',
  'administration',
  'workflows'
]) {
  test(`Restricted token rejects excess ${permission}`, () => {
    assert.throws(() => validatePermissions({
      ...restricted,
      [permission]: 'write'
    }, 'attempt-registration'));
  });
}

test('Restricted token rejects insufficient issue access', () => {
  assert.throws(() => validatePermissions({
    issues: 'read',
    metadata: 'read'
  }, 'attempt-registration'));
});

test('Restricted token rejects missing metadata access', () => {
  assert.throws(() => validatePermissions({
    issues: 'write'
  }, 'attempt-registration'));
});

test('Restricted token cannot satisfy controlled profile', () => {
  assert.throws(() => validatePermissions(restricted));
});

test('Unsupported profile rejected before authentication', async () => {
  await assert.rejects(
    createInstallationToken('unrestricted'),
    /Unsupported token profile/
  );
});

test('Permission objects are independently generated', () => {
  const first = tokenPermissions('attempt-registration');
  first.contents = 'write';

  assert.deepEqual(
    tokenPermissions('attempt-registration'),
    {issues: 'write'}
  );
});
