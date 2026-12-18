import test from 'node:test';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';

import {
  createAppJWT,
  validatePermissions
} from '../../../scripts/engineering/security/github-app-auth.mjs';

const keys = crypto.generateKeyPairSync('rsa', {
  modulusLength: 2048
});

const permissions = {
  contents: 'write',
  issues: 'write',
  pull_requests: 'write',
  metadata: 'read'
};

test('JWT has valid RSA signature', () => {
  const jwt = createAppJWT('12345', keys.privateKey);
  const [header, payload, signature] = jwt.split('.');

  assert.ok(crypto.verify(
    'RSA-SHA256',
    Buffer.from(`${header}.${payload}`),
    keys.publicKey,
    Buffer.from(signature, 'base64url')
  ));
});

test('JWT lifetime is restricted', () => {
  const jwt = createAppJWT('12345', keys.privateKey);

  const payload = JSON.parse(
    Buffer.from(jwt.split('.')[1], 'base64url')
  );

  assert.equal(payload.iss, '12345');
  assert.ok(payload.exp - payload.iat <= 600);
});

test('Invalid App ID rejected', () => {
  assert.throws(() =>
    createAppJWT('invalid', keys.privateKey)
  );
});

test('Invalid private key rejected', () => {
  assert.throws(() =>
    createAppJWT('12345', 'invalid')
  );
});

test('Expected permissions accepted', () => {
  assert.equal(validatePermissions(permissions), true);
});

test('Administration permission rejected', () => {
  assert.throws(() =>
    validatePermissions({
      ...permissions,
      administration: 'write'
    })
  );
});

test('Deployment permission rejected', () => {
  assert.throws(() =>
    validatePermissions({
      ...permissions,
      deployments: 'write'
    })
  );
});

test('Workflow permission rejected', () => {
  assert.throws(() =>
    validatePermissions({
      ...permissions,
      workflows: 'write'
    })
  );
});

test('Insufficient contents permission rejected', () => {
  assert.throws(() =>
    validatePermissions({
      ...permissions,
      contents: 'read'
    })
  );
});

test('Missing issue permission rejected', () => {
  const incomplete = { ...permissions };
  delete incomplete.issues;

  assert.throws(() =>
    validatePermissions(incomplete)
  );
});
