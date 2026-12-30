import test from 'node:test';
import assert from 'node:assert/strict';

import {
  generateKeyPairSync,
  sign
} from 'node:crypto';

import {
  publicKeyFingerprint,
  verifyDetachedSignature
} from '../../../scripts/engineering/security/self-managed-signatures.mjs';

function fixture() {
  const { privateKey, publicKey } =
    generateKeyPairSync('ed25519');

  const payload = Buffer.from(
    'SEC-004 qualification fixture'
  );

  const publicKeyPem = publicKey.export({
    type: 'spki',
    format: 'pem'
  });

  return {
    payload,
    signature: sign(null, payload, privateKey),
    publicKeyPem,
    trustedKeyFingerprint:
      publicKeyFingerprint(publicKeyPem)
  };
}

test('verifies trusted Ed25519 signature', () => {
  const result = verifyDetachedSignature(fixture());

  assert.equal(result.signature_verified, true);
  assert.equal(result.supplied_fingerprint_matched, true);
});

test('verification grants no release permissions', () => {
  const result = verifyDetachedSignature(fixture());

  for (const [key, value] of Object.entries(result)) {
    if (key.endsWith('_authorized')) {
      assert.equal(value, false);
    }
  }

  assert.equal(result.trust_policy_verified, false);
  assert.equal(result.qualification_complete, false);
});

test('rejects modified payload', () => {
  const f = fixture();
  f.payload = Buffer.from('modified');

  assert.throws(
    () => verifyDetachedSignature(f),
    /Signature verification failed/
  );
});

test('rejects modified signature', () => {
  const f = fixture();
  f.signature[0] ^= 1;

  assert.throws(
    () => verifyDetachedSignature(f),
    /Signature verification failed/
  );
});

test('rejects valid signature from untrusted key', () => {
  const trusted = fixture();
  const untrusted = fixture();

  untrusted.trustedKeyFingerprint =
    trusted.trustedKeyFingerprint;

  assert.throws(
    () => verifyDetachedSignature(untrusted),
    /Untrusted signing key/
  );
});

test('rejects missing trust fingerprint', () => {
  const f = fixture();
  delete f.trustedKeyFingerprint;

  assert.throws(
    () => verifyDetachedSignature(f),
    /Trusted key fingerprint required/
  );
});

test('rejects malformed trust fingerprint', () => {
  const f = fixture();
  f.trustedKeyFingerprint = 'invalid';

  assert.throws(
    () => verifyDetachedSignature(f)
  );
});

test('rejects unsupported signing algorithm', () => {
  const { publicKey } = generateKeyPairSync('ec', {
    namedCurve: 'prime256v1'
  });

  assert.throws(
    () => publicKeyFingerprint(publicKey.export({
      type: 'spki',
      format: 'pem'
    })),
    /Unsupported signing algorithm/
  );
});

test('rejects truncated signature', () => {
  const f = fixture();
  f.signature = f.signature.subarray(0, 32);

  assert.throws(
    () => verifyDetachedSignature(f)
  );
});

test('rejects empty payload', () => {
  const f = fixture();
  f.payload = Buffer.alloc(0);

  assert.throws(
    () => verifyDetachedSignature(f)
  );
});

test('rejects invalid public key', () => {
  const f = fixture();
  f.publicKeyPem = 'invalid';

  assert.throws(
    () => verifyDetachedSignature(f)
  );
});

test('fingerprint independent of PEM line endings', () => {
  const f = fixture();

  assert.equal(
    publicKeyFingerprint(
      f.publicKeyPem.replace(/\n/g, '\r\n')
    ),
    f.trustedKeyFingerprint
  );
});
