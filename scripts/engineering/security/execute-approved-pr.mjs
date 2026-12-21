import assert from 'node:assert/strict';

const REPO = 'vishchandran/resilience-sim';

export async function executeApprovedPR({
  proposal,
  authorization,
  adapter
}) {
  assert.equal(proposal.schema_version, 1);
  assert.equal(proposal.validation, 'PASS');
  assert.equal(proposal.humanApprovalRequired, true);

  assert.equal(authorization.repository, REPO);
  assert.equal(authorization.mode, 'CONTROLLED_EXECUTION');
  assert.equal(authorization.writeAuthorized, true);

  assert.equal(
    authorization.sourceCommit,
    proposal.sourceCommit
  );

  for (const key of [
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(proposal[key], false);
    assert.equal(authorization[key], false);
  }

  assert.match(
    proposal.sourceCommit,
    /^[a-f0-9]{40}$/
  );

  assert.match(
    proposal.candidateTree,
    /^[a-f0-9]{40}$/
  );

  assert.match(
    proposal.branch,
    /^automation\/sec004-(registration|remediation)-[a-f0-9]{16,64}$/
  );

  assert.ok(Array.isArray(proposal.files));
  assert.ok(proposal.files.length > 0);

  assert.equal(
    new Set(proposal.files).size,
    proposal.files.length
  );

  const registration =
    proposal.branch.startsWith(
      'automation/sec004-registration-'
    );

  const allowed = registration
    ? [
        'docs/00-program-governance/engineering-issues-register.csv',
        'docs/00-program-governance/engineering-issues-register.md'
      ]
    : [
        'config/security/base-images.json',
        'infra/build/python/Dockerfile',
        'infra/build/python-runtime/Dockerfile',
        'infra/build/validation/Dockerfile',
        'infra/build/postgresql/Dockerfile'
      ];

  assert.ok(
    proposal.files.every(file => allowed.includes(file))
  );

  if (registration) {
    assert.equal(proposal.files.length, 2);
    assert.equal(
      authorization.registrationPRAuthorized,
      true
    );
  } else {
    assert.equal(
      authorization.remediationPRAuthorized,
      true
    );
  }

  await adapter.verifyContext();

  const existing = await adapter.findOpenPR(
    proposal.branch
  );

  if (existing) {
    await adapter.verifyPR(existing, proposal);

    return {
      schema_version: 1,
      result: 'EXISTING_PR_RECOVERED',
      pullRequest: existing.number,
      humanApprovalRequired: true,
      mergeAuthorized: false
    };
  }

  await adapter.verifyContext();

  // The adapter must verify the exact source, tree and
  // changed files before creating or recovering a branch.
  await adapter.ensureCandidateBranch(proposal);

  await adapter.verifyContext();

  const created = await adapter.createPR(proposal);

  await adapter.verifyPR(created, proposal);

  return {
    schema_version: 1,
    result: 'PR_CREATION_VERIFIED',
    pullRequest: created.number,
    humanApprovalRequired: true,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };
}
