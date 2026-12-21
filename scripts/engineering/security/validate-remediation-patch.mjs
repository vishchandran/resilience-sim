import assert from 'node:assert/strict';
import crypto from 'node:crypto';

const ALLOWED = new Set([
  'config/security/base-images.json',
  'infra/build/python/Dockerfile',
  'infra/build/python-runtime/Dockerfile',
  'infra/build/validation/Dockerfile',
  'infra/build/postgresql/Dockerfile'
]);

export function patchHash(patch) {
  assert.equal(typeof patch, 'string');

  return crypto.createHash('sha256')
    .update(patch)
    .digest('hex');
}

export function validatePatch({
  patch,
  expectedHash,
  proposals,
  changedFiles
}) {
  assert.equal(typeof patch, 'string');
  assert.ok(patch.trim().length > 0);

  assert.match(expectedHash, /^[a-f0-9]{64}$/);
  assert.equal(patchHash(patch), expectedHash);

  assert.equal(proposals.schema_version, 1);
  assert.ok(Array.isArray(proposals.proposals));
  assert.ok(proposals.proposals.length > 0);

  assert.ok(Array.isArray(changedFiles));
  assert.ok(changedFiles.length > 0);

  const expected = new Set();

  for (const proposal of proposals.proposals) {
    assert.equal(proposal.humanApprovalRequired, true);
    assert.equal(proposal.publicationAuthorized, false);
    assert.equal(proposal.issueClosureAuthorized, false);

    assert.ok(Array.isArray(proposal.changes));
    assert.ok(proposal.changes.length > 0);

    for (const change of proposal.changes) {
      assert.ok(
        ALLOWED.has(change.path),
        `Prohibited proposal path: ${change.path}`
      );

      assert.equal(typeof change.current, 'string');
      assert.equal(typeof change.proposed, 'string');
      assert.notEqual(change.current, change.proposed);

      expected.add(change.path);
    }
  }

  const actual = new Set();

  for (const file of changedFiles) {
    assert.ok(
      ALLOWED.has(file),
      `Prohibited patch path: ${file}`
    );

    assert.ok(!actual.has(file));
    actual.add(file);
  }

  assert.deepEqual(
    [...actual].sort(),
    [...expected].sort(),
    'Patch scope differs from approved proposals'
  );

  assert.ok(!/^GIT binary patch$/m.test(patch));
  assert.ok(!/^Binary files /m.test(patch));

  assert.ok(!/^(new file mode|deleted file mode|old mode|new mode) /m.test(patch));

  assert.ok(!/^(rename from|rename to|copy from|copy to) /m.test(patch));

  return {
    schema_version: 1,
    patchSha256: expectedHash,
    files: [...actual].sort(),
    validation: 'PASS',
    humanApprovalRequired: true,
    prCreationAuthorized: false,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };
}
