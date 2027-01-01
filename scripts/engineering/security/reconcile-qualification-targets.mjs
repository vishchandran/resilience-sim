import fs from 'node:fs';
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';

export function reconcileTargets(report, lock, build) {

  assert.equal(report.coverageComplete, true);
  assert.equal(lock.schema_version, 1);
  assert.equal(lock.platform, 'linux/arm64');
  assert.equal(lock.strategy, 'PACKAGE_REBUILD');
  assert.equal(lock.packageBytesVerified, true);

  assert.equal(build.schema_version, 1);
  assert.equal(build.platform, 'linux/arm64');
  assert.equal(build.buildExecution, 'PASS');

  for (const record of [lock, build]) {
    for (const key of [
      'prAuthorized',
      'publicationAuthorized',
      'deploymentAuthorized',
      'issueClosureAuthorized'
    ]) {
      assert.equal(record[key], false);
    }
  }

  assert.equal(report.plan.schema_version, 1);
  assert.equal(report.plan.platform, 'linux/arm64');
  assert.ok(Array.isArray(report.plan.unresolved));
  assert.equal(report.plan.unresolved.length, 0);

  const candidates = report.plan.packageCandidates;

  assert.ok(Array.isArray(candidates));
  assert.equal(candidates.length, 1);

  const candidate = candidates[0];

  assert.equal(lock.packages.length, 1);

  const pkg = lock.packages[0];

  assert.equal(pkg.name, candidate.packageName);
  assert.equal(pkg.version, candidate.packageVersion);

  assert.equal(lock.baseImage, candidate.baseReference);

  function scope(values) {
    assert.ok(Array.isArray(values));
    assert.ok(values.length > 0);
    assert.equal(new Set(values).size, values.length);

    for (const component of values) {
      assert.ok([
        'python-runtime',
        'reference-service'
      ].includes(component));
    }

    return [...values].sort();
  }

  const expected = scope(candidate.components);
  assert.deepEqual(
    scope(report.plan.affectedComponents),
    expected
  );
  const locked = scope(lock.affectedComponents);
  const built = scope(build.images.map(item => item.component));

  assert.deepEqual(locked, expected);
  assert.deepEqual(built, expected);

  for (const image of build.images) {
    assert.equal(image.build, 'PASS');
    assert.equal(image.installedPackageValidation, 'PASS');
    assert.equal(image.runtimeSmokeValidation, 'PASS');
    assert.equal(image.identityType, 'local-image-id');
    assert.match(image.identity, /^sha256:[a-f0-9]{64}$/);
  }

  assert.ok(Array.isArray(candidate.vulnerabilities));
  assert.ok(candidate.vulnerabilities.length > 0);

  return {
    schema_version: 1,
    platform: 'linux/arm64',
    strategy: 'PACKAGE_REBUILD',
    affectedComponents: expected,
    package: pkg.name,
    fixedVersion: pkg.version,
    packageSha256: pkg.sha256,
    targetedVulnerabilities: candidate.vulnerabilities,
    affectedScopeReconciliation: 'PASS',
    targetedVulnerabilityVerification: 'PENDING',
    securityQualification: 'PENDING',
    prAuthorized: false,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };
}

function main() {
  const [planFile, lockFile, buildFile, output] =
    process.argv.slice(2);

  assert.ok(planFile && lockFile && buildFile && output);

  const read = file => JSON.parse(fs.readFileSync(file));

  const result = reconcileTargets(
    read(planFile),
    read(lockFile),
    read(buildFile)
  );

  fs.writeFileSync(
    output,
    JSON.stringify(result, null, 2) + '\n',
    { flag: 'wx' }
  );

  console.log(JSON.stringify(result, null, 2));
}

if (process.argv[1] &&
    import.meta.url === pathToFileURL(process.argv[1]).href) {
  main();
}
