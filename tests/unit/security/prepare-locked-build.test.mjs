import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createHash } from 'node:crypto';

import {
  prepareLockedBuild
} from '../../../scripts/engineering/security/prepare-locked-build.mjs';

const base = `python:3.12-alpine@sha256:${'a'.repeat(64)}`;

const repository =
  'https://dl-cdn.alpinelinux.org/alpine/v3.25/main';

const filename = 'example-package-1.0-r2.apk';

const payload = Buffer.from('SYNTHETIC TEST PACKAGE');

const digest = createHash('sha256')
  .update(payload)
  .digest('hex');

function fixture(t) {
  const root = fs.mkdtempSync(
    path.join(os.tmpdir(), 'sec004-locked-build-')
  );

  t.after(() => fs.rmSync(root, {
    recursive: true,
    force: true
  }));

  const acquisitionDirectory = path.join(root, 'acquisition');
  const repositoryRoot = path.join(root, 'repository');
  const outputDirectory = path.join(root, 'output');

  fs.mkdirSync(acquisitionDirectory);

  for (const component of ['python', 'python-runtime']) {
    const directory = path.join(
      repositoryRoot, 'infra/build', component
    );

    fs.mkdirSync(directory, { recursive: true });

    fs.writeFileSync(
      path.join(directory, 'Dockerfile'),
      [
        `FROM ${base}`,
        'ARG ALPINE_UPDATES=',
        'RUN apk upgrade --no-cache',
        'WORKDIR /app',
        'USER 10001:10001',
        'EXPOSE 8080'
      ].join('\n') + '\n'
    );
  }

  const evidence = {
    [filename]: payload,
    'package.sha256': `${digest}  ${filename}\n`,
    'architecture.txt': 'aarch64\n',
    'repository.txt': `${repository}\n`,
    'base-image.txt': `${base}\n`
  };

  for (const [name, content] of Object.entries(evidence)) {
    fs.writeFileSync(
      path.join(acquisitionDirectory, name),
      content
    );
  }

  const lock = {
    schema_version: 1,
    platform: 'linux/arm64',
    strategy: 'PACKAGE_REBUILD',
    baseImage: base,
    affectedComponents: [
      'python-runtime',
      'reference-service'
    ],
    packages: [{
      name: 'example-package',
      version: '1.0-r2',
      architecture: 'aarch64',
      repository,
      filename,
      sha256: digest,
      bytes: payload.length
    }],
    packageInputFingerprint: 'b'.repeat(64),
    packageBytesVerified: true,
    fullRuntimeQualificationRequired: true,
    rebuildAuthorized: false,
    prAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };

  return {
    lock,
    acquisitionDirectory,
    repositoryRoot,
    outputDirectory
  };
}

test('generates only affected candidate definitions', t => {
  const input = fixture(t);
  const result = prepareLockedBuild(input);

  assert.equal(result.candidates.length, 2);
  assert.equal(result.packageBytesVerified, true);
  assert.equal(result.offlinePackageInstallation, true);

  for (const candidate of result.candidates) {
    const content = fs.readFileSync(
      path.join(input.outputDirectory, candidate.filename),
      'utf8'
    );

    assert.ok(content.includes('RUN --network=none'));
    assert.ok(content.includes('apk verify'));
    assert.ok(content.includes('apk add --no-network'));
    assert.ok(content.includes('USER 10001:10001'));
    assert.ok(content.includes('EXPOSE 8080'));
    assert.ok(!content.includes('apk upgrade --no-cache'));
    assert.ok(!content.includes('--allow-untrusted'));

    const original = fs.readFileSync(
      path.join(input.repositoryRoot, candidate.sourceDockerfile),
      'utf8'
    );

    assert.ok(original.includes('RUN apk upgrade --no-cache'));
  }

  assert.equal(result.rebuildAuthorized, false);
  assert.equal(result.prAuthorized, false);
  assert.equal(result.publicationAuthorized, false);
  assert.equal(result.deploymentAuthorized, false);
  assert.equal(result.issueClosureAuthorized, false);
});

test('single affected component remains isolated', t => {
  const input = fixture(t);

  input.lock.affectedComponents = ['python-runtime'];

  const result = prepareLockedBuild(input);

  assert.equal(result.candidates.length, 1);
  assert.equal(result.candidates[0].component, 'python-runtime');

  assert.ok(!fs.existsSync(
    path.join(input.outputDirectory, 'reference-service.Dockerfile')
  ));
});

const negativeCases = [
  ['tampered package bytes', input => {
    fs.appendFileSync(
      path.join(input.acquisitionDirectory, filename),
      'tampered'
    );
  }],
  ['incorrect package checksum', input => {
    input.lock.packages[0].sha256 = '0'.repeat(64);
  }],
  ['incorrect package size', input => {
    input.lock.packages[0].bytes++;
  }],
  ['unverified package bytes', input => {
    input.lock.packageBytesVerified = false;
  }],
  ['unsupported architecture', input => {
    input.lock.packages[0].architecture = 'x86_64';
  }],
  ['unsupported platform', input => {
    input.lock.platform = 'linux/amd64';
  }],
  ['mutable base reference', input => {
    input.lock.baseImage = 'python:3.12-alpine';
  }],
  ['base identity mismatch', input => {
    fs.writeFileSync(
      path.join(input.acquisitionDirectory, 'base-image.txt'),
      `python:3.12-alpine@sha256:${'c'.repeat(64)}`
    );
  }],
  ['untrusted package repository', input => {
    input.lock.packages[0].repository =
      'https://example.invalid/packages';
  }],
  ['repository evidence mismatch', input => {
    fs.writeFileSync(
      path.join(input.acquisitionDirectory, 'repository.txt'),
      'https://example.invalid/packages'
    );
  }],
  ['architecture evidence mismatch', input => {
    fs.writeFileSync(
      path.join(input.acquisitionDirectory, 'architecture.txt'),
      'x86_64'
    );
  }],
  ['checksum evidence mismatch', input => {
    fs.writeFileSync(
      path.join(input.acquisitionDirectory, 'package.sha256'),
      `${'0'.repeat(64)}  ${filename}\n`
    );
  }],
  ['package path traversal', input => {
    input.lock.packages[0].filename = '../outside.apk';
  }],
  ['unsupported component', input => {
    input.lock.affectedComponents = ['grafana'];
  }],
  ['duplicate component', input => {
    input.lock.affectedComponents = [
      'python-runtime', 'python-runtime'
    ];
  }],
  ['empty component scope', input => {
    input.lock.affectedComponents = [];
  }],
  ['multiple package inputs', input => {
    input.lock.packages.push({
      ...input.lock.packages[0]
    });
  }],
  ['qualification bypass', input => {
    input.lock.fullRuntimeQualificationRequired = false;
  }],
  ['unexpected build definition', input => {
    fs.appendFileSync(
      path.join(
        input.repositoryRoot,
        'infra/build/python/Dockerfile'
      ),
      '\nRUN apk upgrade --no-cache\n'
    );
  }],
  ['symbolic package link', input => {
    const packageFile = path.join(
      input.acquisitionDirectory, filename
    );

    fs.renameSync(packageFile, `${packageFile}.original`);
    fs.symlinkSync(`${packageFile}.original`, packageFile);
  }]
];

for (const flag of [
  'rebuildAuthorized',
  'prAuthorized',
  'publicationAuthorized',
  'deploymentAuthorized',
  'issueClosureAuthorized'
]) {
  negativeCases.push([
    `unauthorized ${flag}`,
    input => { input.lock[flag] = true; }
  ]);
}

for (const [name, mutate] of negativeCases) {
  test(`rejects ${name}`, t => {
    const input = fixture(t);
    mutate(input);

    assert.throws(() => prepareLockedBuild(input));

    assert.ok(!fs.existsSync(input.outputDirectory));
  });
}

test('existing output cannot be overwritten', t => {
  const input = fixture(t);

  prepareLockedBuild(input);

  const resultFile = path.join(
    input.outputDirectory, 'build-preparation.json'
  );

  const before = fs.readFileSync(resultFile);

  assert.throws(() => prepareLockedBuild(input));

  assert.deepEqual(fs.readFileSync(resultFile), before);
});

test('identical inputs generate identical candidate definitions', t => {
  const input = fixture(t);

  const first = prepareLockedBuild(input);

  const second = prepareLockedBuild({
    ...input,
    outputDirectory: `${input.outputDirectory}-repeat`
  });

  assert.deepEqual(first, second);
});
