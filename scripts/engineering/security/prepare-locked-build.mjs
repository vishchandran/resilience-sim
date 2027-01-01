import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { pathToFileURL } from 'node:url';

const COMPONENTS = Object.freeze({
  'python-runtime': {
    dockerfile: 'infra/build/python-runtime/Dockerfile',
    base: 'python'
  },
  'reference-service': {
    dockerfile: 'infra/build/python/Dockerfile',
    base: 'python'
  }
});

const sha256 = bytes =>
  createHash('sha256').update(bytes).digest('hex');

function readRegular(file) {
  assert.ok(
    fs.lstatSync(file).isFile(),
    `Not a regular file: ${file}`
  );

  return fs.readFileSync(file);
}

export function prepareLockedBuild({
  lock,
  acquisitionDirectory,
  repositoryRoot,
  outputDirectory
}) {
  assert.equal(lock.schema_version, 1);
  assert.equal(lock.platform, 'linux/arm64');
  assert.equal(lock.strategy, 'PACKAGE_REBUILD');
  assert.equal(lock.packageBytesVerified, true);
  assert.equal(lock.fullRuntimeQualificationRequired, true);

  for (const key of [
    'rebuildAuthorized',
    'prAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(lock[key], false, key);
  }

  assert.match(
    lock.baseImage,
    /^(docker\.io\/library\/)?python:[a-zA-Z0-9._-]+@sha256:[a-f0-9]{64}$/
  );

  assert.ok(Array.isArray(lock.affectedComponents));
  assert.ok(lock.affectedComponents.length > 0);

  assert.equal(
    new Set(lock.affectedComponents).size,
    lock.affectedComponents.length
  );

  assert.ok(Array.isArray(lock.packages));
  assert.equal(lock.packages.length, 1);

  const pkg = lock.packages[0];

  assert.match(pkg.name, /^[a-zA-Z0-9][a-zA-Z0-9._+-]*$/);
  assert.match(pkg.version, /^[0-9][a-zA-Z0-9._+-]*-r[0-9]+$/);
  assert.match(pkg.sha256, /^[a-f0-9]{64}$/);
  assert.equal(pkg.architecture, 'aarch64');

  assert.match(
    pkg.repository,
    /^https:\/\/dl-cdn\.alpinelinux\.org\/alpine\/v3\.[0-9]+\/(main|community)$/
  );

  assert.equal(
    pkg.filename,
    `${pkg.name}-${pkg.version}.apk`
  );

  assert.ok(Number.isSafeInteger(pkg.bytes));
  assert.ok(pkg.bytes > 0);

  const packageBytes = readRegular(
    path.join(acquisitionDirectory, pkg.filename)
  );

  assert.equal(packageBytes.length, pkg.bytes);
  assert.equal(sha256(packageBytes), pkg.sha256);

  assert.equal(
    readRegular(
      path.join(acquisitionDirectory, 'base-image.txt')
    ).toString().trim(),
    lock.baseImage
  );

  assert.equal(
    readRegular(
      path.join(acquisitionDirectory, 'architecture.txt')
    ).toString().trim(),
    'aarch64'
  );

  assert.equal(
    readRegular(
      path.join(acquisitionDirectory, 'repository.txt')
    ).toString().trim(),
    pkg.repository
  );

  const checksum = readRegular(
    path.join(acquisitionDirectory, 'package.sha256')
  ).toString().trim().split(/\s+/);

  assert.deepEqual(checksum, [pkg.sha256, pkg.filename]);

  const candidates = [];

  for (const component of [...lock.affectedComponents].sort()) {
    assert.ok(
      Object.hasOwn(COMPONENTS, component),
      `Unsupported component: ${component}`
    );

    const definition = COMPONENTS[component];

    const original = readRegular(
      path.join(repositoryRoot, definition.dockerfile)
    ).toString();

    const basePattern = /^FROM (\S+)$/gm;
    const bases = [...original.matchAll(basePattern)];

    assert.equal(bases.length, 1);

    assert.match(
      bases[0][1],
      /^(docker\.io\/library\/)?python:[a-zA-Z0-9._-]+@sha256:[a-f0-9]{64}$/
    );

    const upgrade = 'RUN apk upgrade --no-cache';

    assert.equal(
      original.split(upgrade).length - 1,
      1
    );

    const install = [
      'RUN --network=none \\',
      '    --mount=type=bind,from=sec004_packages,source=.,target=/tmp/sec004-packages,readonly \\',
      `    echo '${pkg.sha256}  /tmp/sec004-packages/${pkg.filename}' | sha256sum -c - \\`,
      `    && apk verify /tmp/sec004-packages/${pkg.filename} \\`,
      `    && apk add --no-network /tmp/sec004-packages/${pkg.filename} \\`,
      `    && awk -v name='${pkg.name}' -v version='${pkg.version}' 'BEGIN { RS=""; FS="\\n"; matches=0 } { p=""; v=""; for (i=1; i<=NF; i++) { if ($i ~ /^P:/) p=substr($i,3); if ($i ~ /^V:/) v=substr($i,3); } if (p==name && v==version) matches++ } END { exit(matches==1 ? 0 : 1) }' /lib/apk/db/installed`
    ].join('\n');

    const candidate = original
      .replace(bases[0][0], `FROM ${lock.baseImage}`)
      .replace(upgrade, upgrade + '\n' + install);

    assert.ok(candidate.includes(upgrade));
    assert.ok(!candidate.includes('--allow-untrusted'));

    candidates.push({
      component,
      sourceDockerfile: definition.dockerfile,
      sourceSha256: sha256(original),
      candidateSha256: sha256(candidate),
      filename: `${component}.Dockerfile`,
      content: candidate
    });
  }

  // Complete validation before creating output.
  fs.mkdirSync(outputDirectory, { mode: 0o700 });

  const packageDirectory = path.join(
    outputDirectory, 'packages'
  );

  fs.mkdirSync(packageDirectory, { mode: 0o700 });

  fs.writeFileSync(
    path.join(packageDirectory, pkg.filename),
    packageBytes,
    { mode: 0o600, flag: 'wx' }
  );

  for (const candidate of candidates) {
    fs.writeFileSync(
      path.join(outputDirectory, candidate.filename),
      candidate.content,
      { mode: 0o600, flag: 'wx' }
    );
  }

  const result = {
    schema_version: 1,
    platform: 'linux/arm64',
    strategy: 'PACKAGE_REBUILD',
    baseImage: lock.baseImage,
    packageSha256: pkg.sha256,
    packageInputFingerprint: lock.packageInputFingerprint,
    candidates: candidates.map(({ content, ...rest }) => rest),
    packageBytesVerified: true,
    offlinePackageInstallation: true,
    fullUpgradeInputsPinned: false,
    runtimeQualificationRequired: true,
    repositorySnapshotVerified: false,
    durableAvailabilityVerified: false,
    licensingClearanceVerified: false,
    rebuildAuthorized: false,
    prAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };

  fs.writeFileSync(
    path.join(outputDirectory, 'build-preparation.json'),
    JSON.stringify(result, null, 2) + '\n',
    { mode: 0o600, flag: 'wx' }
  );

  return result;
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(
    path.resolve(process.argv[1])
  ).href
) {
  assert.equal(process.argv.length, 6);

  const [lockFile, acquisitionDirectory,
    repositoryRoot, outputDirectory] = process.argv.slice(2);

  const result = prepareLockedBuild({
    lock: JSON.parse(readRegular(lockFile).toString()),
    acquisitionDirectory,
    repositoryRoot,
    outputDirectory
  });

  console.log(JSON.stringify(result, null, 2));
}
