import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { constants } from 'node:fs';
import {
  open, realpath, lstat
} from 'node:fs/promises';
import {
  resolve, relative, isAbsolute, sep
} from 'node:path';

function validateRelativePath(path) {
  assert(typeof path === 'string' && path.length > 0);
  assert(!isAbsolute(path));
  assert(!path.includes('\\'));
  assert(!path.includes('\0'));
  assert(path.split('/').every(
    part => part && part !== '.' && part !== '..'
  ));
}

function validateDigest(value) {
  assert(
    typeof value === 'string' &&
    /^sha256:[a-f0-9]{64}$/.test(value),
    'Invalid SHA-256 digest'
  );
}

async function resolveInput(root, path) {
  validateRelativePath(path);

  const base = await realpath(root);
  let current = base;

  for (const part of path.split('/')) {
    current = resolve(current, part);
    const info = await lstat(current);

    assert(
      !info.isSymbolicLink(),
      `Symbolic link rejected: ${path}`
    );
  }

  const actual = await realpath(current);
  const rel = relative(base, actual);

  assert(rel && !isAbsolute(rel));
  assert(rel !== '..' && !rel.startsWith(`..${sep}`));

  return actual;
}

export async function verifyLocalInput(root, input) {
  validateDigest(input.sha256);

  const path = await resolveInput(root, input.path);

  const handle = await open(
    path,
    constants.O_RDONLY |
    constants.O_NOFOLLOW |
    constants.O_NONBLOCK
  );

  try {
    const before = await handle.stat({ bigint: true });

    assert(before.isFile(), 'Input is not a regular file');

    const hash = createHash('sha256');
    let bytes = 0;

    for await (const chunk of handle.createReadStream({
      autoClose: false
    })) {
      hash.update(chunk);
      bytes += chunk.length;
    }

    const after = await handle.stat({ bigint: true });

    for (const field of [
      'dev', 'ino', 'size', 'mtimeNs', 'ctimeNs'
    ]) {
      assert.equal(
        before[field],
        after[field],
        'Input changed during verification'
      );
    }

    assert.equal(BigInt(bytes), before.size);

    const actual = `sha256:${hash.digest('hex')}`;

    assert.equal(
      actual,
      input.sha256,
      `Checksum mismatch: ${input.path}`
    );

    return {
      path: input.path,
      sha256: actual,
      bytes,
      status: 'CHECKSUM_VERIFIED'
    };
  } finally {
    await handle.close();
  }
}

export async function verifyInputManifest(root, manifest) {
  assert.equal(manifest.schema_version, 1);
  assert.equal(manifest.platform, 'linux/arm64');

  assert(Array.isArray(manifest.inputs));
  assert(manifest.inputs.length > 0);

  const paths = new Set();
  const results = [];

  for (const input of manifest.inputs) {
    assert(!paths.has(input.path), 'Duplicate input path');
    paths.add(input.path);

    results.push(await verifyLocalInput(root, input));
  }

  return {
    schema_version: 1,
    platform: manifest.platform,
    verified_inputs: results.length,
    inputs: results,
    checksum_verification_complete: true,
    source_authentication_complete: false,
    signature_verification_complete: false,
    execution_authorized: false,
    publication_authorized: false,
    deployment_authorized: false
  };
}
