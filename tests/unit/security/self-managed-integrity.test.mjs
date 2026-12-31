import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import {
  mkdtemp, writeFile, mkdir, symlink, rm
} from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

import {
  verifyLocalInput,
  verifyInputManifest
} from '../../../scripts/engineering/security/self-managed-integrity.mjs';

const sha = data =>
  `sha256:${createHash('sha256').update(data).digest('hex')}`;

async function fixture(t) {
  const root = await mkdtemp(join(tmpdir(), 'sec004-'));

  t.after(() => rm(root, {
    recursive: true, force: true
  }));

  await mkdir(join(root, 'inputs'));
  await writeFile(join(root, 'inputs/source.tar'), 'source');
  await writeFile(join(root, 'inputs/go.sum'), 'dependencies');

  const inputs = [
    { path: 'inputs/source.tar', sha256: sha('source') },
    { path: 'inputs/go.sum', sha256: sha('dependencies') }
  ];

  return {
    root,
    inputs,
    manifest: {
      schema_version: 1,
      platform: 'linux/arm64',
      inputs
    }
  };
}

test('verifies actual input bytes', async t => {
  const f = await fixture(t);
  const result = await verifyLocalInput(f.root, f.inputs[0]);

  assert.equal(result.status, 'CHECKSUM_VERIFIED');
  assert.equal(result.bytes, 6);
});

test('verifies complete manifest', async t => {
  const f = await fixture(t);
  const result = await verifyInputManifest(f.root, f.manifest);

  assert.equal(result.verified_inputs, 2);
  assert.equal(result.checksum_verification_complete, true);
});

test('checksum verification grants no permissions', async t => {
  const f = await fixture(t);
  const result = await verifyInputManifest(f.root, f.manifest);

  for (const [key, value] of Object.entries(result)) {
    if (key.endsWith('_authorized')) assert.equal(value, false);
  }

  assert.equal(result.signature_verification_complete, false);
  assert.equal(result.source_authentication_complete, false);
});

test('rejects modified input', async t => {
  const f = await fixture(t);
  await writeFile(join(f.root, f.inputs[0].path), 'modified');

  await assert.rejects(
    verifyLocalInput(f.root, f.inputs[0]),
    /Checksum mismatch/
  );
});

test('rejects missing input', async t => {
  const f = await fixture(t);

  await assert.rejects(verifyLocalInput(f.root, {
    path: 'missing.tar', sha256: sha('missing')
  }));
});

test('rejects malformed digest', async t => {
  const f = await fixture(t);

  await assert.rejects(verifyLocalInput(f.root, {
    ...f.inputs[0], sha256: 'invalid'
  }));
});

test('rejects traversal', async t => {
  const f = await fixture(t);

  await assert.rejects(verifyLocalInput(f.root, {
    path: '../outside', sha256: sha('outside')
  }));
});

test('rejects absolute path', async t => {
  const f = await fixture(t);

  await assert.rejects(verifyLocalInput(f.root, {
    path: join(f.root, f.inputs[0].path),
    sha256: f.inputs[0].sha256
  }));
});

test('rejects symbolic link', async t => {
  const f = await fixture(t);

  await symlink(
    join(f.root, f.inputs[0].path),
    join(f.root, 'link')
  );

  await assert.rejects(verifyLocalInput(f.root, {
    path: 'link', sha256: f.inputs[0].sha256
  }), /Symbolic link/);
});

test('rejects symbolic link directory', async t => {
  const f = await fixture(t);

  await symlink(
    join(f.root, 'inputs'),
    join(f.root, 'linked-inputs')
  );

  await assert.rejects(verifyLocalInput(f.root, {
    path: 'linked-inputs/source.tar',
    sha256: f.inputs[0].sha256
  }), /Symbolic link/);
});

test('rejects directory input', async t => {
  const f = await fixture(t);

  await assert.rejects(verifyLocalInput(f.root, {
    path: 'inputs', sha256: sha('')
  }));
});

test('rejects duplicate manifest input', async t => {
  const f = await fixture(t);
  f.manifest.inputs.push(f.inputs[0]);

  await assert.rejects(
    verifyInputManifest(f.root, f.manifest),
    /Duplicate input/
  );
});

test('rejects empty manifest', async t => {
  const f = await fixture(t);
  f.manifest.inputs = [];

  await assert.rejects(
    verifyInputManifest(f.root, f.manifest)
  );
});

test('rejects wrong platform', async t => {
  const f = await fixture(t);
  f.manifest.platform = 'linux/amd64';

  await assert.rejects(
    verifyInputManifest(f.root, f.manifest)
  );
});
