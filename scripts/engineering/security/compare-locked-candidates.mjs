import { checkScan } from './local-scan-identity.mjs';
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { compare, decide } from './compare-runtime.mjs';

const [buildFile, output] = process.argv.slice(2);

assert.ok(buildFile);
assert.ok(output);

const read = file => JSON.parse(
  fs.readFileSync(file, 'utf8')
);

const build = read(buildFile);

assert.equal(build.buildExecution, 'PASS');
assert.equal(build.platform, 'linux/arm64');
assert.equal(build.mode, 'ENGINEERING_QUALIFICATION');

assert.ok(Array.isArray(build.images));
assert.ok(build.images.length > 0);

assert.equal(build.schema_version, 1);

for (const key of [
  'prAuthorized',
  'mergeAuthorized',
  'publicationAuthorized',
  'deploymentAuthorized',
  'issueClosureAuthorized'
]) {
  assert.equal(build[key], false, key);
}

for (const image of build.images) {
  assert.equal(image.build, 'PASS');
  assert.equal(image.platform, 'linux/arm64');
  assert.equal(image.identityType, 'local-image-id');
  assert.equal(image.installedPackageValidation, 'PASS');
  assert.equal(image.runtimeSmokeValidation, 'PASS');
  assert.match(image.identity, /^sha256:[a-f0-9]{64}$/);
}

const snapshot = read(
  path.join(output, 'database-snapshot.json')
);

assert.equal(snapshot.schema_version, 1);
assert.match(snapshot.databaseSha256, /^[a-f0-9]{64}$/);

const seen = new Set();

const results = build.images.map(image => {
  const component = image.component;

  assert.ok([
    'python-runtime',
    'reference-service'
  ].includes(component));

  assert.ok(!seen.has(component));
  seen.add(component);

  const baseline = read(path.join(
    output, `${component}-baseline.json`
  ));

  const candidate = read(path.join(
    output, `${component}-candidate.json`
  ));

  assert.match(
    baseline.Metadata.ImageID,
    /^sha256:[a-f0-9]{64}$/
  );

  const proofFile = path.join(output, component+'-candidate.json.proof');
  const proof = fs.existsSync(proofFile) ? read(proofFile) : undefined;
  checkScan(image.identity, candidate.Metadata.ImageID, proof);

  return {
    ...compare(component, baseline, candidate),
    baselineIdentity: baseline.Metadata.ImageID,
    candidateProof: proof,
    candidateIdentity: image.identity,
    identityType: 'local-image-id'
  };
});

const comparisonDecision = decide(results);

const resolved = results.reduce(
  (total, item) => total + item.resolved, 0
);

const introduced = results.reduce(
  (total, item) => total + item.introduced, 0
);

const remaining = results.reduce(
  (total, item) => total + item.candidate, 0
);

const passed =
  resolved > 0 &&
  introduced === 0 &&
  remaining === 0 &&
  results.every(item => item.publicationGate === 'PASS');

const result = {
  schema_version: 1,
  mode: 'ENGINEERING_QUALIFICATION',
  platform: 'linux/arm64',
  databaseSha256: snapshot.databaseSha256,
  results,
  resolved,
  introduced,
  remaining,
  comparisonDecision,
  securityQualification: passed ? 'PASS' : 'HOLD_FOR_REVIEW',
  fullFunctionalRegression: 'PENDING',
  integrationQualification: 'PENDING',
  capacityQualification: 'PENDING',
  recoveryQualification: 'PENDING',
  humanApprovalRequired: true,
  prAuthorized: false,
  mergeAuthorized: false,
  publicationAuthorized: false,
  deploymentAuthorized: false,
  issueClosureAuthorized: false
};

fs.writeFileSync(
  path.join(output, 'security-qualification.json'),
  JSON.stringify(result, null, 2) + '\n',
  { flag: 'wx' }
);

console.log(JSON.stringify(result, null, 2));

if (!passed) process.exitCode = 78;
