import assert from 'node:assert/strict';

import {
  createHash,
  createPublicKey,
  verify
} from 'node:crypto';

export function sha256(data) {
  return `sha256:${createHash('sha256')
    .update(data).digest('hex')}`;
}

export function publicKeyFingerprint(publicKeyPem) {
  const key = createPublicKey(publicKeyPem);

  assert.equal(
    key.asymmetricKeyType,
    'ed25519',
    'Unsupported signing algorithm'
  );

  return sha256(key.export({
    type: 'spki',
    format: 'der'
  }));
}

export function verifyDetachedSignature({
  payload,
  signature,
  publicKeyPem,
  trustedKeyFingerprint
}) {
  assert(Buffer.isBuffer(payload));
  assert(payload.length > 0);

  assert(Buffer.isBuffer(signature));
  assert.equal(signature.length, 64);

  assert(
    typeof trustedKeyFingerprint === 'string' &&
    /^sha256:[a-f0-9]{64}$/.test(trustedKeyFingerprint),
    'Trusted key fingerprint required'
  );

  const fingerprint =
    publicKeyFingerprint(publicKeyPem);

  assert.equal(
    fingerprint,
    trustedKeyFingerprint,
    'Untrusted signing key'
  );

  const key = createPublicKey(publicKeyPem);

  assert(
    verify(null, payload, key, signature),
    'Signature verification failed'
  );

  return {
    algorithm: 'Ed25519',
    payload_sha256: sha256(payload),
    signature_sha256: sha256(signature),
    public_key_fingerprint: fingerprint,
    signature_verified: true,
    supplied_fingerprint_matched: true,
    trust_policy_verified: false,
    qualification_complete: false,
    execution_authorized: false,
    publication_authorized: false,
    deployment_authorized: false
  };
}
