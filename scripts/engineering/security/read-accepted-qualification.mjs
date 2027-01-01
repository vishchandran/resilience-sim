import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

import {
  validateSelfManagedConfig
} from './self-managed-strategy.mjs';

const SHA = /^[a-f0-9]{64}$/;
const DIGEST = /^sha256:[a-f0-9]{64}$/;
const REVISION = /^[a-f0-9]{40}$/;

const CONFIG = 'config/security/self-managed-remediation.json';

function git(root, args) {
  const command = process.platform === 'darwin'
    ? '/usr/bin/arch'
    : 'git';

  const parameters = process.platform === 'darwin'
    ? ['-arm64', '/usr/bin/git', ...args]
    : args;

  return execFileSync(command, parameters, {
    cwd: root,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe']
  }).trim();
}

export function bindAcceptedQualification({
  candidate,
  historicalCandidate,
  lockBytes
}) {
  const q = candidate.engineering_qualification;

  assert.equal(q.status, 'accepted');
  assert.equal(q.platform, 'linux/arm64');
  assert.match(q.qualified_digest, DIGEST);
  assert.match(q.build_lock_sha256, SHA);
  assert.match(q.accepted_revision, REVISION);
  assert.match(q.qualification_revision, REVISION);

  assert.equal(q.release_authorized, false);
  assert.equal(q.authenticated_build_provenance, false);

  assert.equal(candidate.id, historicalCandidate.id);

  assert.deepEqual(
    q,
    historicalCandidate.engineering_qualification
  );

  assert.equal(
    candidate.build_inputs.status,
    'locked'
  );

  assert.equal(
    candidate.build_inputs.lock_file,
    `infra/build/self-managed/${candidate.id}/build-lock.json`
  );

  assert.deepEqual(
    candidate.build_inputs,
    historicalCandidate.build_inputs
  );

  const actual = crypto.createHash('sha256')
    .update(lockBytes)
    .digest('hex');

  return {
    component: candidate.id,
    platform: q.platform,
    historicalQualification: 'ACCEPTED',
    recordedIdentity: q.qualified_digest,
    identityType: 'UNVERIFIED',
    acceptedRevision: q.accepted_revision,
    qualificationRevision: q.qualification_revision,
    buildLockMatches: actual === q.build_lock_sha256,
    engineeringCiRun: q.engineering_ci_run,
    hostedSigningRun: q.hosted_signing_run,
    ownerAcceptanceDate: q.owner_acceptance_date,
    outstandingReleaseControls:
      q.outstanding_release_controls,
    currentScanVerified: false,
    materialInputsVerified: false,
    authenticatedBuildProvenance: false,
    executionAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false
  };
}

export function readAcceptedQualifications(root) {
  const config = JSON.parse(
    fs.readFileSync(path.join(root, CONFIG), 'utf8')
  );

  validateSelfManagedConfig(config);

  const results = [];

  for (const candidate of config.candidates) {
    const q = candidate.engineering_qualification;

    if (q?.status !== 'accepted') continue;

    assert.match(q.accepted_revision, REVISION);
    assert.match(q.qualification_revision, REVISION);

    for (const revision of [
      q.accepted_revision,
      q.qualification_revision
    ]) {
      git(root, [
        'merge-base', '--is-ancestor',
        revision, 'HEAD'
      ]);
    }

    // Use the committed configuration as the historical
    // record, not an untrusted working-tree assertion.
    const committed = JSON.parse(
      git(root, ['show', `HEAD:${CONFIG}`])
    );

    const historicalCandidate = committed.candidates.find(
      item => item.id === candidate.id
    );

    assert.ok(historicalCandidate);

    const lockFile = candidate.build_inputs.lock_file;

    assert.equal(
      lockFile,
      `infra/build/self-managed/${candidate.id}/build-lock.json`
    );

    const absoluteLock = path.join(root, lockFile);

    assert.ok(fs.lstatSync(absoluteLock).isFile());

    results.push(bindAcceptedQualification({
      candidate,
      historicalCandidate,
      lockBytes: fs.readFileSync(absoluteLock)
    }));
  }

  return {
    schema_version: 1,
    platform: 'linux/arm64',
    records: results,
    executionAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false
  };
}
