import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';

const [planFile, acquisitionDirectory, outputFile] =
  process.argv.slice(2);

assert.equal(process.argv.length, 5);

const report = JSON.parse(
  fs.readFileSync(planFile, 'utf8')
);

assert.equal(report.schema_version, 1);
assert.equal(
  report.plan.decision,
  'ASSESS_REMEDIATION_CANDIDATES'
);

assert.equal(report.coverageComplete, true);
assert.equal(report.plan.unresolved.length, 0);

// Current controlled implementation handles one package candidate.
assert.equal(report.plan.packageCandidates.length, 1);

const candidate = report.plan.packageCandidates[0];

assert.match(candidate.packageName, /^[a-z0-9][a-z0-9+_.-]*$/);
assert.match(candidate.packageVersion, /^[a-zA-Z0-9][a-zA-Z0-9+_.~-]*$/);

assert.ok(Array.isArray(candidate.components));
assert.ok(candidate.components.length > 0);

const read = filename => {
  const file = path.join(acquisitionDirectory, filename);

  assert.ok(fs.lstatSync(file).isFile());

  return fs.readFileSync(file, 'utf8').trim();
};

const filename =
  `${candidate.packageName}-${candidate.packageVersion}.apk`;

const packageFile = path.join(
  acquisitionDirectory,
  filename
);

assert.ok(fs.lstatSync(packageFile).isFile());

const bytes = fs.readFileSync(packageFile);

assert.ok(bytes.length > 0);

const sha256 = createHash('sha256')
  .update(bytes)
  .digest('hex');

assert.equal(
  sha256,
  read('package.sha256').split(/\s+/)[0]
);

assert.equal(read('architecture.txt'), 'aarch64');

const repository = read('repository.txt');

assert.match(
  repository,
  /^https:\/\/dl-cdn\.alpinelinux\.org\/alpine\/v3\.\d+\/(?:main|community)$/
);

const baseImage = read('base-image.txt');

assert.match(
  baseImage,
  /@sha256:[a-f0-9]{64}$/
);

assert.equal(baseImage, candidate.baseReference);

const material = {
  schema_version: 1,
  platform: 'linux/arm64',
  strategy: 'PACKAGE_REBUILD',
  baseImage,
  affectedComponents: [...new Set(candidate.components)].sort(),
  packages: [{
    name: candidate.packageName,
    version: candidate.packageVersion,
    architecture: 'aarch64',
    repository,
    filename,
    sha256,
    bytes: bytes.length
  }]
};

const result = {
  ...material,
  packageInputFingerprint: createHash('sha256')
    .update(JSON.stringify(material))
    .digest('hex'),
  packageBytesVerified: true,
  acquisitionSignatureVerification: 'REQUIRES_TRUSTED_EVIDENCE',
  repositorySnapshotVerified: false,
  durableAvailabilityVerified: false,
  materialBuildDefinitionVerified: false,
  licensingClearanceVerified: false,
  fullRuntimeQualificationRequired: true,
  rebuildAuthorized: false,
  prAuthorized: false,
  publicationAuthorized: false,
  deploymentAuthorized: false,
  issueClosureAuthorized: false
};

fs.writeFileSync(
  outputFile,
  JSON.stringify(result, null, 2) + '\n',
  { flag: 'wx' }
);

console.log(JSON.stringify(result, null, 2));
