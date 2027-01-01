import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {verifyManifest,resolveArm64} from './verify-external-image-identity.mjs';

// Docker's containerd image store identifies an index or manifest.
// Trivy identifies its platform-specific configuration.
export function checkScan(identity,config,proof) {
  assert.match(identity,/^sha256:[a-f0-9]{64}$/);
  assert.match(config,/^sha256:[a-f0-9]{64}$/);
  if (identity === config) return;
  const read = digest => verifyManifest(Buffer.from(proof[digest],'base64'),digest);
  const root = read(identity);
  const digest = resolveArm64(root,identity);
  assert.equal(read(digest).config.digest,config);
}

export function localProof(identity,config) {
  assert.match(identity,/^sha256:[a-f0-9]{64}$/);
  if (identity === config) return;
  const dir = fs.mkdtempSync(path.join(os.tmpdir(),'sec004-oci-'));
  const file = path.join(dir,'image.tar');
  const proof = {};
  try {
    execFileSync('docker',['save','-o',file,identity]);
    function read(digest) {
      assert.match(digest,/^sha256:[a-f0-9]{64}$/);
      const bytes = execFileSync('tar',['-xOf',file,'blobs/sha256/'+digest.slice(7)]);
      proof[digest] = bytes.toString('base64');
      return verifyManifest(bytes,digest);
    }
    const digest = resolveArm64(read(identity),identity);
    if (digest !== identity) read(digest);
    checkScan(identity,config,proof);
    return proof;
  } finally {
    fs.rmSync(dir,{recursive:true});
  }
}
