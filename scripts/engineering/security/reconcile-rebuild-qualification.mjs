import assert from 'node:assert/strict';

import {
  assessRebuildQualification
} from './assess-rebuild-qualification.mjs';

export function reconcileRebuildQualification(
  lifecycle,
  evidence,
  eligibility
) {
  assert.equal(lifecycle.schema_version, 1);
  assert.equal(evidence.schema_version, 1);
  assert.equal(eligibility.schema_version, 1);

  if (lifecycle.decision !== 'PROPOSE_REBUILD') {
    return {
      changed: false,
      evidence,
      eligibility
    };
  }

  assert.equal(evidence.decision, lifecycle.decision);
  assert.equal(eligibility.prAuthorized, false);

  assert.ok(Array.isArray(lifecycle.results));

  const comparisons = lifecycle.results.map(record => {
    const comparison =
      record.overall ??
      record.publishedToCandidate ??
      record.publishedToRemediation;

    assert.ok(comparison, 'Missing overall comparison');

    return {
      component:
        record.component ?? record.id ?? record.image,
      baseline: comparison.baseline,
      candidate: comparison.candidate,
      resolved: comparison.resolved,
      introduced: comparison.introduced,
      publicationGate: comparison.publicationGate
    };
  });

  const qualification = assessRebuildQualification({
    schema_version: 1,
    decision: lifecycle.decision,
    comparisons,
    validations: evidence,
    fullFunctionalRegressionRequired:
      evidence.fullFunctionalRegressionRequired
  });

  return {
    changed: true,
    evidence: {
      ...evidence,
      rebuildQualification: qualification
    },
    eligibility: {
      ...eligibility,
      decision: qualification.decision,
      reasons: qualification.qualificationPassed
        ? ['Qualified rebuild requires verified source patch']
        : qualification.reasons,
      humanApprovalRequired: true,
      rebuildAuthorized: false,
      prAuthorized: false,
      mergeAuthorized: false,
      publicationAuthorized: false,
      deploymentAuthorized: false,
      issueClosureAuthorized: false
    }
  };
}
