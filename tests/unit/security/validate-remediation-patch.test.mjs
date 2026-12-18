import test from 'node:test';
import assert from 'node:assert/strict';

import {
  patchHash,
  validatePatch
} from '../../../scripts/engineering/security/validate-remediation-patch.mjs';

function fixture() {
  const file = 'infra/build/python/Dockerfile';

  const patch = [
    `diff --git a/${file} b/${file}`,
    `--- a/${file}`,
    `+++ b/${file}`,
    '@@ -1 +1 @@',
    '-FROM old',
    '+FROM new',
    ''
  ].join('\n');

  return {
    patch,
    expectedHash: patchHash(patch),
    proposals: {
      schema_version: 1,
      proposals: [{
        humanApprovalRequired: true,
        publicationAuthorized: false,
        issueClosureAuthorized: false,
        changes: [{
          path: file,
          current: 'FROM old',
          proposed: 'FROM new'
        }]
      }]
    },
    changedFiles: [file]
  };
}

test('Verified patch scope accepted', () => {
  const result = validatePatch(fixture());
  assert.equal(result.validation, 'PASS');
});

test('Modified patch rejected', () => {
  const input = fixture();
  input.patch += 'Unexpected content';
  assert.throws(() => validatePatch(input));
});

test('Empty patch rejected', () => {
  const input = fixture();
  input.patch = '';
  input.expectedHash = patchHash(input.patch);
  assert.throws(() => validatePatch(input));
});

test('Unrelated file rejected', () => {
  const input = fixture();
  input.changedFiles.push('README.md');
  assert.throws(() => validatePatch(input));
});

test('Release inventory modification rejected', () => {
  const input = fixture();
  input.changedFiles.push('config/releases/python-runtime.json');
  assert.throws(() => validatePatch(input));
});

test('Workflow modification rejected', () => {
  const input = fixture();
  input.changedFiles.push('.github/workflows/engineering-ci.yml');
  assert.throws(() => validatePatch(input));
});

test('Governance modification rejected', () => {
  const input = fixture();
  input.changedFiles.push(
    'docs/00-program-governance/engineering-issues-register.csv'
  );
  assert.throws(() => validatePatch(input));
});

test('Missing proposed change rejected', () => {
  const input = fixture();

  input.proposals.proposals[0].changes.push({
    path: 'config/security/base-images.json',
    current: 'old',
    proposed: 'new'
  });

  assert.throws(() => validatePatch(input));
});

test('Duplicate changed file rejected', () => {
  const input = fixture();
  input.changedFiles.push(input.changedFiles[0]);
  assert.throws(() => validatePatch(input));
});

test('Unauthorized proposal rejected', () => {
  const input = fixture();
  input.proposals.proposals[0].publicationAuthorized = true;
  assert.throws(() => validatePatch(input));
});

test('Human approval cannot be removed', () => {
  const input = fixture();
  input.proposals.proposals[0].humanApprovalRequired = false;
  assert.throws(() => validatePatch(input));
});

for (const line of [
  'GIT binary patch',
  'new file mode 100644',
  'deleted file mode 100644',
  'old mode 100644',
  'rename from old-file',
  'copy from old-file'
]) {
  test(`Prohibited patch operation: ${line}`, () => {
    const input = fixture();
    input.patch += `${line}\n`;
    input.expectedHash = patchHash(input.patch);
    assert.throws(() => validatePatch(input));
  });
}

test('Patch validation cannot authorize publication or merging', () => {
  const result = validatePatch(fixture());

  assert.equal(result.prCreationAuthorized, false);
  assert.equal(result.mergeAuthorized, false);
  assert.equal(result.publicationAuthorized, false);
  assert.equal(result.deploymentAuthorized, false);
  assert.equal(result.issueClosureAuthorized, false);
});

test('Missing proposals rejected', () => {
  const input = fixture();
  input.proposals.proposals = [];
  assert.throws(() => validatePatch(input));
});
