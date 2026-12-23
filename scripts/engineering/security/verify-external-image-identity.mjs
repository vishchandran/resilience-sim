import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

function sha256(bytes) {
  return 'sha256:' + crypto.createHash('sha256')
    .update(bytes)
    .digest('hex');
}

export function verifyManifest(bytes, digest) {
  assert.match(digest, /^sha256:[a-f0-9]{64}$/);

  assert.equal(
    sha256(bytes),
    digest,
    'Registry manifest digest mismatch'
  );

  const manifest = JSON.parse(bytes.toString('utf8'));

  assert.equal(manifest.schemaVersion, 2);

  return manifest;
}

export function resolveArm64(manifest, digest) {
  if (Array.isArray(manifest.manifests)) {
    const candidates = manifest.manifests.filter(
      entry =>
        entry.platform?.os === 'linux' &&
        entry.platform?.architecture === 'arm64'
    );

    assert.equal(
      candidates.length,
      1,
      'Expected exactly one Linux ARM64 manifest'
    );

    return candidates[0].digest;
  }

  assert.ok(manifest.config);

  return digest;
}

export function verifyIdentity(
  reference, identity, manifest, report
) {
  assert.equal(identity.Os, 'linux');
  assert.equal(identity.Architecture, 'arm64');

  assert.ok(
    identity.RepoDigests?.includes(reference),
    'Registered repository digest missing'
  );

  assert.equal(report.SchemaVersion, 2);
  assert.equal(report.ArtifactType, 'container_image');

  const configuration = manifest.config?.digest;

  assert.match(
    configuration,
    /^sha256:[a-f0-9]{64}$/
  );

  assert.equal(
    report.Metadata?.ImageID,
    configuration,
    'Scanner configuration identity mismatch'
  );

  return configuration;
}

function retrieve(reference) {
  return execFileSync(
    'docker',
    [
      'buildx',
      'imagetools',
      'inspect',
      '--raw',
      reference
    ],
    { maxBuffer: 16 * 1024 * 1024 }
  );
}

function main() {
  const [reference, name, directory] =
    process.argv.slice(2);

  assert.match(name, /^[a-z0-9-]+$/);

  assert.match(
    reference,
    /^[a-z0-9][a-z0-9./:_-]*@sha256:[a-f0-9]{64}$/
  );

  const [repository, digest] = reference.split('@');

  const indexBytes = retrieve(reference);

  const index = verifyManifest(indexBytes, digest);

  const arm64Digest = resolveArm64(index, digest);

  const manifestBytes = arm64Digest === digest
    ? indexBytes
    : retrieve(`${repository}@${arm64Digest}`);

  const manifest = verifyManifest(
    manifestBytes,
    arm64Digest
  );

  const [identity] = JSON.parse(
    fs.readFileSync(
      `${directory}/${name}-identity.json`,
      'utf8'
    )
  );

  const report = JSON.parse(
    fs.readFileSync(
      `${directory}/${name}.json`,
      'utf8'
    )
  );

  const configuration = verifyIdentity(
    reference, identity, manifest, report
  );

  const mapping = {
    registered_reference: reference,
    registry_digest: digest,
    arm64_manifest_digest: arm64Digest,
    configuration_digest: configuration,
    docker_image_id: identity.Id,
    scanner_image_id: report.Metadata.ImageID,
    platform: 'linux/arm64',
    verified: true
  };

  fs.writeFileSync(
    `${directory}/${name}-registry-manifest.json`,
    indexBytes
  );

  fs.writeFileSync(
    `${directory}/${name}-arm64-manifest.json`,
    manifestBytes
  );

  fs.writeFileSync(
    `${directory}/${name}-identity-mapping.json`,
    JSON.stringify(mapping, null, 2) + '\n'
  );

  console.log(JSON.stringify(mapping, null, 2));
  console.log(`PASS: Verified image identity — ${name}`);
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  main();
}
