import assert from 'node:assert/strict';

import {
  executeApprovedPR
} from './execute-approved-pr.mjs';

export async function executeSecurityProposals({
  authorization,
  registration,
  remediation,
  registrationEnabled,
  remediationEnabled,
  adapter,
  record
}) {
  assert.equal(
    authorization.mode,
    'CONTROLLED_EXECUTION'
  );

  assert.equal(
    authorization.repository,
    'vishchandran/resilience-sim'
  );

  for (const key of [
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(authorization[key], false);
  }

  const results = [];

  if (registration && registrationEnabled === true) {
    assert.equal(
      registration.sourceCommit,
      authorization.sourceCommit
    );

    assert.ok(
      registration.registrations.length > 0
    );

    const result = await executeApprovedPR({
      proposal: registration,
      authorization: {
        ...authorization,
        writeAuthorized: true,
        registrationPRAuthorized: true,
        remediationPRAuthorized: false
      },
      adapter
    });

    const entry = {
      type: 'REGISTRATION_PR',
      ...result
    };

    results.push(entry);
    await record(entry);
  }

  if (remediation && remediationEnabled === true) {
    const approved = authorization.operations.filter(
      item =>
        item.type === 'REVIEW_REMEDIATION_PR' &&
        item.disposition === 'EXECUTE_REMEDIATION_PR' &&
        item.authorized === true
    );

    assert.equal(approved.length, 1);

    const result = await executeApprovedPR({
      proposal: remediation,
      authorization: {
        ...authorization,
        registrationPRAuthorized: false,
        remediationPRAuthorized: true
      },
      adapter
    });

    const entry = {
      type: 'REMEDIATION_PR',
      ...result
    };

    results.push(entry);
    await record(entry);
  }

  return {
    schema_version: 1,
    results,
    humanApprovalRequired: true,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };
}
