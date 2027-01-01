import { createHash as materialCreateHash } from 'node:crypto';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';

const DIGEST = /^sha256:[a-f0-9]{64}$/;
const COMMIT = /^[a-f0-9]{40}$/;
const NAME = /^[a-z0-9][a-z0-9._+-]*$/;
const VERSION = /^[a-zA-Z0-9][a-zA-Z0-9._+~:-]*$/;

function digest(value, field) {
  assert.equal(typeof value, 'string');
  assert.match(value, DIGEST, `Invalid ${field}`);
  return value;
}

function text(value, pattern, field) {
  assert.equal(typeof value, 'string');
  assert.match(value, pattern, `Invalid ${field}`);
  return value;
}

function compare(a, b) {
  return a < b ? -1 : a > b ? 1 : 0;
}

export function identifyRemediationInputs(input) {
  assert.equal(input.schema_version, 1);
  assert.equal(input.platform, 'linux/arm64');

  const component = text(
    input.component, NAME, 'component'
  );

  const sourceCommit = text(
    input.sourceCommit, COMMIT, 'source commit'
  );

  const strategy = input.strategy;

  assert.ok([
    'OFFICIAL_IMAGE',
    'PACKAGE_REBUILD',
    'SELF_MANAGED'
  ].includes(strategy));

  const image = input.image;

  assert.ok(image && typeof image === 'object');

  assert.equal(typeof image.repository, 'string');

  assert.match(
    image.repository,
    /^[a-z0-9][a-z0-9./:_-]*$/
  );

  const normalizedImage = {
    repository: image.repository,
    manifestDigest: digest(
      image.manifestDigest,
      'platform manifest digest'
    )
  };

  assert.ok(Array.isArray(input.packages));

  const seen = new Set();

  const packages = input.packages.map(item => {
    const name = text(item.name, NAME, 'package name');

    assert.ok(!seen.has(name), 'Duplicate package');
    seen.add(name);

    assert.equal(item.architecture, 'aarch64');

    return {
      name,
      version: text(
        item.version, VERSION, 'package version'
      ),
      architecture: item.architecture,
      artifactDigest: digest(
        item.artifactDigest, 'package artifact digest'
      ),
      repositorySnapshotDigest: digest(
        item.repositorySnapshotDigest,
        'repository snapshot digest'
      )
    };
  }).sort((a, b) => compare(a.name, b.name));

  if (strategy === 'PACKAGE_REBUILD') {
    assert.ok(
      packages.length > 0,
      'Package rebuild requires immutable package inputs'
    );
  }

  let buildInputsDigest = null;

  if (input.buildInputsDigest !== undefined) {
    buildInputsDigest = digest(
      input.buildInputsDigest,
      'build inputs digest'
    );
  }

  if (strategy === 'SELF_MANAGED') {
    assert.ok(
      buildInputsDigest,
      'Self-managed remediation requires build input identity'
    );
  }

  const canonical = {
    schema_version: 1,
    platform: input.platform,
    component,
    sourceCommit,
    strategy,
    image: normalizedImage,
    packages,
    buildInputsDigest
  };

  const fingerprint = 'sha256:' + createHash('sha256')
    .update(JSON.stringify(canonical))
    .digest('hex');

  return {
    canonical,
    fingerprint,
    identityVerified: false,
    inputsPinned: false,
    qualificationRequired: true,
    prAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false
  };
}

// Source revision remains part of execution traceability.
// Duplicate-build decisions use verified material inputs.
export function identifyMaterialRemediationInputs(
  input,
  materialBuildDefinitionDigest
) {
  assert.match(
    materialBuildDefinitionDigest,
    /^sha256:[a-f0-9]{64}$/
  );

  const execution = identifyRemediationInputs(input);

  const {
    sourceCommit,
    ...materialInputs
  } = execution.canonical;

  assert.equal(sourceCommit, input.sourceCommit);

  const canonical = {
    ...materialInputs,
    materialBuildDefinitionDigest
  };

  const fingerprint = 'sha256:' + materialCreateHash('sha256')
    .update(JSON.stringify(canonical))
    .digest('hex');

  return {
    schema_version: 1,
    component: input.component,
    sourceCommit,
    canonical,
    fingerprint,
    materialInputsVerified: false,
    executionAuthorized: false,
    prAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false
  };
}
