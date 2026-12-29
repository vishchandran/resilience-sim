import assert from 'node:assert/strict';

export function resolveRegistrationTarget({
  finding,
  catalogue,
  associations
}) {
  assert.ok(Array.isArray(finding.exposure));
  assert.ok(finding.exposure.length > 0);
  assert.ok(Array.isArray(associations));
  assert.ok(catalogue && typeof catalogue === 'object');

  const targets = new Map();
  const unresolved = [];

  for (const exposure of finding.exposure) {
    assert.equal(typeof exposure.image, 'string');
    assert.ok(exposure.image.trim());

    const matches = associations.filter(
      item => item.image === exposure.image
    );

    if (matches.length !== 1) {
      unresolved.push({
        image: exposure.image,
        reason: matches.length === 0
          ? 'UNMAPPED_IMAGE'
          : 'AMBIGUOUS_IMAGE_MAPPING'
      });
      continue;
    }

    const mapping = matches[0];

    if (mapping.approved !== true) {
      unresolved.push({
        image: exposure.image,
        reason: 'UNAPPROVED_MAPPING'
      });
      continue;
    }

    if (mapping.productionExposure !== false) {
      unresolved.push({
        image: exposure.image,
        reason: 'PRODUCTION_EXPOSURE_REVIEW_REQUIRED'
      });
      continue;
    }

    if (!Array.isArray(mapping.targetIds) ||
        mapping.targetIds.length === 0) {
      unresolved.push({
        image: exposure.image,
        reason: 'MISSING_TARGET_MAPPING'
      });
      continue;
    }

    for (const id of mapping.targetIds) {
      if (!Object.hasOwn(catalogue, id)) {
        unresolved.push({
          image: exposure.image,
          reason: 'UNKNOWN_GOVERNANCE_TARGET',
          targetId: id
        });
        continue;
      }

      const target = catalogue[id];

      if (
        target.id !== id ||
        typeof target.target !== 'string' ||
        typeof target.date !== 'string' ||
        !/^\d{4}-\d{2}-\d{2}$/.test(target.date)
      ) {
        unresolved.push({
          image: exposure.image,
          reason: 'INVALID_GOVERNANCE_TARGET',
          targetId: id
        });
        continue;
      }

      if (/^(complete|completed|approved|closed)$/i
        .test(target.status)) {
        unresolved.push({
          image: exposure.image,
          reason: 'COMPLETED_MILESTONE_REVIEW_REQUIRED',
          targetId: id
        });
        continue;
      }

      targets.set(id, target);
    }
  }

  const controls = {
    writeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };

  if (unresolved.length > 0 || targets.size === 0) {
    return {
      disposition: 'OWNER_REVIEW_REQUIRED',
      target: null,
      unresolved,
      ...controls
    };
  }

  const ordered = [...targets.values()].sort(
    (a, b) =>
      a.date.localeCompare(b.date) ||
      a.id.localeCompare(b.id)
  );

  return {
    disposition: 'TARGET_RESOLVED',
    target: ordered[0].target,
    targetId: ordered[0].id,
    applicableTargetIds: ordered.map(item => item.id),
    unresolved: [],
    ...controls
  };
}
