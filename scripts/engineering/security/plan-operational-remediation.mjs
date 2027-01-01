import assert from 'node:assert/strict';

const COMPONENT_BASES = Object.freeze({
  'python-runtime': 'python',
  'reference-service': 'python',
  'validation-probe': 'alpine',
  'postgresql': 'postgresql'
});

const DIGEST = /^sha256:[a-f0-9]{64}$/;

export function parsePackageUpdate(value) {
  assert.equal(typeof value, 'string');

  const match = value.trim().match(
    /^([a-zA-Z0-9][a-zA-Z0-9._+-]*)-([0-9][a-zA-Z0-9._+-]*-r[0-9]+)\s+<\s+([0-9][a-zA-Z0-9._+-]*-r[0-9]+)$/
  );

  assert.ok(match, `Invalid package update: ${value}`);

  return {
    name: match[1],
    installedVersion: match[2],
    availableVersion: match[3]
  };
}

export function planOperationalRemediation(input) {
  assert.equal(input.schema_version, 1);
  assert.equal(input.platform, 'linux/arm64');
  assert.equal(input.discovery.schema_version, 1);
  assert.equal(input.discovery.platform, input.platform);
  assert.ok(Array.isArray(input.discovery.results));
  assert.ok(Array.isArray(input.findings));

  const bases = new Map();

  for (const record of input.discovery.results) {
    assert.ok(Object.values(COMPONENT_BASES).includes(record.id));
    assert.ok(!bases.has(record.id));
    assert.equal(record.status, 'CHECKED');
    assert.match(record.approvedDigest, DIGEST);
    assert.match(record.upstreamDigest, DIGEST);
    assert.equal(typeof record.imageUpdateAvailable, 'boolean');
    assert.ok(Array.isArray(record.packageUpdates));

    const packages = new Map();

    for (const value of record.packageUpdates) {
      const parsed = parsePackageUpdate(value);

      assert.ok(!packages.has(parsed.name));

      packages.set(parsed.name, parsed);
    }

    bases.set(record.id, { ...record, packages });
  }

  const candidates = new Map();
  const unresolved = [];
  const seen = new Set();

  for (const finding of input.findings) {
    assert.ok(Object.hasOwn(COMPONENT_BASES, finding.component));
    assert.match(finding.imageIdentity, DIGEST);
    assert.match(finding.vulnerabilityId, /^CVE-[0-9]{4}-[0-9]+$/);
    assert.match(finding.packageName, /^[a-zA-Z0-9][a-zA-Z0-9._+-]*$/);
    assert.equal(typeof finding.installedVersion, 'string');
    assert.equal(typeof finding.fixedVersion, 'string');

    const findingKey = JSON.stringify([
      finding.component,
      finding.imageIdentity,
      finding.vulnerabilityId,
      finding.packageName,
      finding.installedVersion,
      finding.fixedVersion
    ]);

    if (seen.has(findingKey)) continue;

    seen.add(findingKey);

    const baseId = COMPONENT_BASES[finding.component];
    const base = bases.get(baseId);

    assert.ok(base, `Missing discovery record: ${baseId}`);

    const update = base.packages.get(finding.packageName);

    // An exact match is conservative. A different available
    // version requires authoritative version comparison.
    if (!update ||
        !finding.fixedVersion ||
        update.availableVersion !== finding.fixedVersion) {
      unresolved.push({
        ...finding,
        reason: 'EXACT_FIXED_PACKAGE_NOT_ESTABLISHED'
      });

      continue;
    }

    const key = JSON.stringify([
      baseId,
      base.upstreamDigest,
      update.name,
      update.availableVersion
    ]);

    if (!candidates.has(key)) {
      candidates.set(key, {
        baseId,
        baseReference: base.reference.replace(
          /@sha256:[a-f0-9]{64}$/,
          `@${base.upstreamDigest}`
        ),
        upstreamDigest: base.upstreamDigest,
        officialImageUpdateAvailable: base.imageUpdateAvailable,
        packageName: update.name,
        packageVersion: update.availableVersion,
        components: new Set(),
        vulnerabilities: new Set(),
        affectedImageIdentities: new Set()
      });
    }

    const candidate = candidates.get(key);

    candidate.components.add(finding.component);
    candidate.vulnerabilities.add(finding.vulnerabilityId);
    candidate.affectedImageIdentities.add(finding.imageIdentity);
  }

  const packageCandidates = [...candidates.values()]
    .map(candidate => ({
      ...candidate,
      components: [...candidate.components].sort(),
      vulnerabilities: [...candidate.vulnerabilities].sort(),
      affectedImageIdentities:
        [...candidate.affectedImageIdentities].sort(),
      officialImageAssessmentRequired: true,
      packageAcquisitionRequiredIfOfficialImageInsufficient: true,
      materialInputsVerified: false,
      attemptRegistrationVerified: false
    }))
    .sort((a, b) =>
      `${a.baseId}/${a.packageName}/${a.packageVersion}`.localeCompare(
        `${b.baseId}/${b.packageName}/${b.packageVersion}`
      )
    );

  const affectedComponents = [...new Set(
    packageCandidates.flatMap(candidate => candidate.components)
  )].sort();

  return {
    schema_version: 1,
    platform: input.platform,
    decision: seen.size === 0
      ? 'MONITOR'
      : packageCandidates.length === 0
        ? 'HOLD_NO_VERIFIED_PATCH_CANDIDATE'
        : 'ASSESS_REMEDIATION_CANDIDATES',
    uniqueFindingRecords: seen.size,
    packageCandidates,
    unresolved,
    affectedComponents,
    materialInputsVerified: false,
    attemptRegistrationVerified: false,
    executionAuthorized: false,
    rebuildAuthorized: false,
    prAuthorized: false,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };
}

export function extractRuntimeFindings(component, report) {
  assert.ok(Object.hasOwn(COMPONENT_BASES, component));
  assert.equal(report.SchemaVersion, 2);
  assert.equal(report.ArtifactType, 'container_image');
  assert.ok(Array.isArray(report.Results));
  assert.ok(report.Results.length > 0);

  const imageIdentity = report.Metadata?.ImageID;

  assert.match(imageIdentity, DIGEST);

  const findings = [];

  for (const result of report.Results) {
    for (const vulnerability of result.Vulnerabilities || []) {
      if (!/^CVE-[0-9]{4}-[0-9]+$/.test(
        vulnerability.VulnerabilityID || ''
      )) continue;

      if (result.Type !== 'alpine') continue;

      findings.push({
        component,
        imageIdentity,
        vulnerabilityId: vulnerability.VulnerabilityID,
        packageName: vulnerability.PkgName,
        installedVersion: vulnerability.InstalledVersion,
        fixedVersion: vulnerability.FixedVersion || ''
      });
    }
  }

  return findings;
}
