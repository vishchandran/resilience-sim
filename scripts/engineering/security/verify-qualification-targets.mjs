import { checkScan } from './local-scan-identity.mjs';
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';
import { reconcileTargets } from './reconcile-qualification-targets.mjs';
import { compare } from './compare-runtime.mjs';

export function verifyTargets(plan, lock, build, scans, security) {

  const target = reconcileTargets(plan, lock, build);

  assert.equal(security.schema_version, 1);
  assert.equal(security.platform, 'linux/arm64');
  assert.equal(security.securityQualification, 'PASS');

  for (const key of [
    'prAuthorized',
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(security[key], false);
  }

  const candidate = plan.plan.packageCandidates[0];

  const ids = target.targetedVulnerabilities;

  assert.equal(new Set(ids).size, ids.length);

  for (const id of ids) {
    assert.match(id, /^CVE-[0-9]{4}-[0-9]{4,}$/);
  }

  assert.deepEqual(
    Object.keys(scans).sort(),
    target.affectedComponents
  );

  assert.deepEqual(
    security.results.map(item => item.image).sort(),
    target.affectedComponents
  );

  const expectedIdentities = [
    ...candidate.affectedImageIdentities
  ].sort();

  assert.equal(
    new Set(expectedIdentities).size,
    expectedIdentities.length
  );

  const actualIdentities = [];
  const occurrences = [];
  const observedTargets = new Set();

  function findings(report) {
    assert.equal(report.SchemaVersion, 2);
    assert.equal(report.ArtifactType, 'container_image');
    assert.ok(Array.isArray(report.Results));
    assert.ok(report.Results.length > 0);

    return report.Results.flatMap(result => {
      const vulnerabilities = result.Vulnerabilities ?? [];

      assert.ok(Array.isArray(vulnerabilities));

      return vulnerabilities.map(item => ({
        ...item,
        targetType: result.Type
      }));
    });
  }

  for (const component of target.affectedComponents) {

    const { baseline, candidate: rebuilt } = scans[component];

    const image = build.images.find(
      item => item.component === component
    );

    assert.ok(image);

    actualIdentities.push(baseline.Metadata.ImageID);

    const comparison = compare(component, baseline, rebuilt);

    const recorded = security.results.find(
      item => item.image === component
    );

    assert.ok(recorded);
    checkScan(image.identity, rebuilt.Metadata.ImageID, recorded.candidateProof);

    for (const [key, value] of Object.entries(comparison)) {
      assert.equal(recorded[key], value, key);
    }

    assert.equal(
      recorded.baselineIdentity,
      baseline.Metadata.ImageID
    );

    assert.equal(
      recorded.candidateIdentity,
      image.identity
    );

    const before = findings(baseline);
    const after = findings(rebuilt);

    assert.equal(after.length, 0);

    const targeted = before.filter(item =>
      item.targetType === 'alpine' &&
      item.PkgName === target.package &&
      ids.includes(item.VulnerabilityID)
    );

    assert.ok(
      targeted.length > 0,
      `No targeted findings for ${component}`
    );

    for (const item of targeted) {

      assert.equal(item.FixedVersion, target.fixedVersion);

      assert.ok(!after.some(finding =>
        finding.VulnerabilityID === item.VulnerabilityID &&
        finding.PkgName === target.package
      ));

      observedTargets.add(item.VulnerabilityID);

      occurrences.push({
        component,
        vulnerability: item.VulnerabilityID,
        package: target.package,
        previousVersion: item.InstalledVersion,
        fixedVersion: target.fixedVersion,
        candidateIdentity: image.identity,
        result: 'RESOLVED'
      });
    }
  }

  assert.deepEqual(
    actualIdentities.sort(),
    expectedIdentities
  );

  assert.deepEqual(
    [...observedTargets].sort(),
    [...ids].sort()
  );

  const totalResolved = security.results.reduce(
    (total, item) => total + item.resolved, 0
  );

  assert.equal(security.resolved, totalResolved);
  assert.equal(security.introduced, 0);
  assert.equal(security.remaining, 0);

  return {
    ...target,
    targetedVulnerabilityVerification: 'PASS',
    securityQualification: 'PASS',
    targetedOccurrencesResolved: occurrences.length,
    uniqueTargetedVulnerabilitiesResolved: observedTargets.size,
    occurrences,
    fullFunctionalRegression: 'PENDING',
    integrationQualification: 'PENDING',
    capacityQualification: 'PENDING',
    recoveryQualification: 'PENDING'
  };
}

function main() {
  const [planFile, lockFile, buildFile, directory] =
    process.argv.slice(2);

  assert.ok(planFile && lockFile && buildFile && directory);

  const read = file => JSON.parse(fs.readFileSync(file));

  const plan = read(planFile);
  const lock = read(lockFile);
  const build = read(buildFile);

  const target = reconcileTargets(plan, lock, build);

  const scans = Object.fromEntries(
    target.affectedComponents.map(component => [
      component,
      {
        baseline: read(path.join(
          directory, `${component}-baseline.json`
        )),
        candidate: read(path.join(
          directory, `${component}-candidate.json`
        ))
      }
    ])
  );

  const security = read(path.join(
    directory, 'security-qualification.json'
  ));

  const result = verifyTargets(
    plan, lock, build, scans, security
  );

  fs.writeFileSync(
    path.join(directory, 'target-verification.json'),
    JSON.stringify(result, null, 2) + '\n',
    { flag: 'wx' }
  );

  console.log(JSON.stringify(result, null, 2));
}

if (process.argv[1] &&
    import.meta.url === pathToFileURL(process.argv[1]).href) {
  main();
}
