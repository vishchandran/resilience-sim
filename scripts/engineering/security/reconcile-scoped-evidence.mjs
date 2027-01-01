import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { evaluateScopedEligibility } from './remediation-eligibility.mjs';

const [root, output] = process.argv.slice(2);

assert.ok(root);
assert.ok(output);

function walk(directory) {
  return fs.readdirSync(directory, {
    withFileTypes: true
  }).flatMap(entry => {
    const file = path.join(directory, entry.name);

    assert.equal(entry.isSymbolicLink(), false);

    return entry.isDirectory()
      ? walk(file)
      : entry.isFile() ? [file] : [];
  });
}

const files = walk(root);

function locate(suffix) {
  const matches = files.filter(file =>
    file.endsWith(`/${suffix}`)
  );

  assert.equal(matches.length, 1, suffix);
  return matches[0];
}

function read(suffix) {
  return JSON.parse(fs.readFileSync(locate(suffix), 'utf8'));
}

function digest(file) {
  return createHash('sha256')
    .update(fs.readFileSync(file))
    .digest('hex');
}

function scan(suffix) {
  const report = read(suffix);

  assert.equal(report.SchemaVersion, 2);
  assert.ok(Array.isArray(report.Results));

  const identity = report.Metadata?.ImageID;

  assert.match(identity, /^sha256:[a-f0-9]{64}$/);

  return {
    identity,
    findings: report.Results.reduce(
      (sum, item) => sum + (item.Vulnerabilities || []).length,
      0
    ),
    reportSha256: digest(locate(suffix))
  };
}

const security = read('locked-security/security-qualification.json');
const targets = read('locked-security/target-verification.json');
const functional = read('locked-functional/functional-qualification.json');
const build = read('locked-build/build-execution.json');
const preparation = read('locked-build/definitions/build-preparation.json');
const plan = read('operational-remediation-plan.json');

for (const record of [
  security, targets, functional, build, preparation
]) {
  assert.equal(record.schema_version, 1);
  assert.equal(record.platform, 'linux/arm64');
  assert.equal(record.prAuthorized, false);
  assert.equal(record.publicationAuthorized, false);
  assert.equal(record.deploymentAuthorized, false);
}

assert.equal(security.securityQualification, 'PASS');
assert.equal(security.introduced, 0);
assert.equal(security.remaining, 0);
assert.ok(security.resolved > 0);

assert.equal(targets.affectedScopeReconciliation, 'PASS');
assert.equal(targets.targetedVulnerabilityVerification, 'PASS');
assert.equal(functional.candidateBoundSQLiteRegression, 'PASS');
assert.equal(build.buildExecution, 'PASS');
assert.equal(build.cleanupVerification, 'PASS');

const affected = [...plan.plan.affectedComponents].sort();

assert.deepEqual(
  [...targets.affectedComponents].sort(), affected
);

for (const names of [
  security.results.map(item => item.image),
  functional.results.map(item => item.component),
  build.images.map(item => item.component)
]) {
  assert.deepEqual([...names].sort(), affected);
}

const coverage = [];

for (const component of affected) {
  const image = build.images.find(item =>
    item.component === component
  );

  const comparison = security.results.find(item =>
    item.image === component
  );

  const regression = functional.results.find(item =>
    item.component === component
  );

  assert.equal(image.identity, comparison.candidateIdentity);
  assert.equal(image.identity, regression.candidateIdentity);
  assert.equal(image.build, 'PASS');
  assert.equal(image.installedPackageValidation, 'PASS');
  assert.equal(image.runtimeSmokeValidation, 'PASS');
  assert.equal(comparison.publicationGate, 'PASS');
  assert.equal(comparison.candidate, 0);
  assert.equal(comparison.introduced, 0);
  assert.equal(regression.sqliteFunctionalRegression, 'PASS');
  assert.equal(regression.checksPassed, regression.checksRequired);

  const occurrences = targets.occurrences.filter(item =>
    item.component === component
  );

  assert.ok(occurrences.length > 0);

  for (const occurrence of occurrences) {
    assert.equal(occurrence.candidateIdentity, image.identity);
    assert.equal(occurrence.result, 'RESOLVED');
  }

  coverage.push({
    component,
    identity: image.identity,
    disposition: 'AFFECTED_QUALIFIED',
    findings: comparison.candidate,
    candidateIdentityVerified: true,
    functionalRegression: 'PASS',
    scanVerified: false,
    retainedRecordConsistency: 'PASS'
  });
}

const probe = scan('published/validation-probe.json');

const retained = plan.reportEvidence.find(item =>
  item.component === 'validation-probe'
);

assert.ok(retained);
assert.equal(probe.identity, retained.imageIdentity);
assert.equal(probe.reportSha256, retained.reportSha256);
assert.equal(probe.findings, retained.findingCount);

coverage.push({
  component: 'validation-probe',
  ...probe,
  disposition: 'RETAINED_UNCHANGED',
  retainedRecordConsistency: 'PASS',
  scanVerified: false,
  unchangedIdentityVerified: false,
  buildDefinitionUnchanged: false
});

const postgres = scan('regression-dependencies/postgresql.json');

const application = fs.readFileSync(
  locate('application-functional.log'), 'utf8'
);

for (const marker of [
  'PASS: Reference service functional regression',
  'PASS: PostgreSQL functional regression — 10/10',
  'PASS: All 17 CIAM integration scenarios completed',
  'PASS: All 12 gateway interoperability scenarios',
  'PASS: Managed PostgreSQL application regression',
  'PASS: Regression application image cleanup'
]) {
  assert.ok(application.includes(marker), marker);
}

coverage.push({
  component: 'postgresql',
  ...postgres,
  disposition: 'REGRESSION_DEPENDENCY',
  scanVerified: false,
  dependencyIdentityVerified: false,
  functionalRegression: 'PASS'
});

const evidence = {
  schema_version: 1,
  platform: 'linux/arm64',
  mode: 'RETAINED_EVIDENCE_REPLAY',
  affectedComponents: affected,
  coverage,
  securityQualification: 'PASS',
  targetedVulnerabilityVerification: 'PASS',
  candidateBoundFunctionalRegression: 'PASS',
  applicationRegression: 'PASS',
  integrationRegression: 'PASS',
  cleanupVerification: 'PASS',
  currentScanVerified: false,
  fullUpgradeInputsPinned:
    preparation.fullUpgradeInputsPinned === true,
  repositorySnapshotVerified: false,
  durableAvailabilityVerified: false,
  materialBuildDefinitionVerified: false,
  sourcePatchVerified: false,
  attemptHistoryVerified: false,
  duplicatePRCheckPassed: false,
  prAuthorized: false,
  publicationAuthorized: false,
  deploymentAuthorized: false
};

const eligibility = evaluateScopedEligibility(evidence);

assert.equal(eligibility.prAuthorized, false);

fs.writeFileSync(
  output,
  JSON.stringify({ evidence, eligibility }, null, 2) + '\n',
  { flag: 'wx' }
);

console.log(JSON.stringify({
  affectedComponents: affected,
  coverage: coverage.map(item => ({
    component: item.component,
    disposition: item.disposition,
    findings: item.findings
  })),
  retainedEvidenceConsistency: 'PASS',
  eligibility,
  fullUpgradeInputsPinned: evidence.fullUpgradeInputsPinned
}, null, 2));
