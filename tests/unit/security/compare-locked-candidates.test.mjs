import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const adapter = path.resolve(
  'scripts/engineering/security/compare-locked-candidates.mjs'
);

const digest = character =>
  `sha256:${character.repeat(64)}`;

const finding = (id, packageName = 'sqlite-libs') => ({
  VulnerabilityID: id,
  PkgName: packageName,
  InstalledVersion: '3.54.1-r1',
  FixedVersion: '3.54.1-r2',
  Severity: 'HIGH'
});

const report = (identity, findings) => ({
  SchemaVersion: 2,
  ArtifactType: 'container_image',
  Metadata: { ImageID: identity },
  Results: [{
    Class: 'os-pkgs',
    Type: 'alpine',
    Vulnerabilities: findings
  }]
});

function fixture(t) {
  const directory = fs.mkdtempSync(
    path.join(os.tmpdir(), 'sec004-security-')
  );

  t.after(() => fs.rmSync(directory, {
    recursive: true,
    force: true
  }));

  const write = (name, value) =>
    fs.writeFileSync(
      path.join(directory, name),
      JSON.stringify(value)
    );

  const read = name => JSON.parse(
    fs.readFileSync(path.join(directory, name))
  );

  const build = {
    schema_version: 1,
    buildExecution: 'PASS',
    mode: 'ENGINEERING_QUALIFICATION',
    platform: 'linux/arm64',
    images: [
      ['python-runtime', 'a'],
      ['reference-service', 'b']
    ].map(([component, identity]) => ({
      component,
      identity: digest(identity),
      identityType: 'local-image-id',
      platform: 'linux/arm64',
      build: 'PASS',
      installedPackageValidation: 'PASS',
      runtimeSmokeValidation: 'PASS'
    })),
    prAuthorized: false,
    mergeAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false,
    issueClosureAuthorized: false
  };

  write('build.json', build);

  write('database-snapshot.json', {
    schema_version: 1,
    databaseSha256: 'c'.repeat(64)
  });

  for (const image of build.images) {
    write(`${image.component}-baseline.json`,
      report(digest('d'), [
        finding('CVE-TEST-001'),
        finding('CVE-TEST-002')
      ])
    );

    write(`${image.component}-candidate.json`,
      report(image.identity, [])
    );
  }

  const run = () => spawnSync(
    process.execPath,
    [
      adapter,
      path.join(directory, 'build.json'),
      directory
    ],
    { encoding: 'utf8' }
  );

  return {
    directory, write, read, build, run
  };
}

test('four findings resolved across two affected images', t => {
  const f = fixture(t);
  const execution = f.run();

  assert.equal(execution.status, 0, execution.stderr);

  const result = f.read('security-qualification.json');

  assert.equal(result.securityQualification, 'PASS');
  assert.equal(result.resolved, 4);
  assert.equal(result.introduced, 0);
  assert.equal(result.remaining, 0);
  assert.equal(result.results.length, 2);

  for (const key of [
    'prAuthorized',
    'mergeAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized',
    'issueClosureAuthorized'
  ]) {
    assert.equal(result[key], false);
  }

  assert.equal(result.fullFunctionalRegression, 'PENDING');
  assert.equal(result.humanApprovalRequired, true);
});

test('remaining vulnerability blocks qualification', t => {
  const f = fixture(t);

  f.write('python-runtime-candidate.json',
    report(digest('a'), [finding('CVE-TEST-001')]));

  assert.equal(f.run().status, 78);

  const result = f.read('security-qualification.json');

  assert.equal(result.securityQualification, 'HOLD_FOR_REVIEW');
  assert.equal(result.remaining, 1);
});

test('new vulnerability blocks qualification', t => {
  const f = fixture(t);

  f.write('python-runtime-candidate.json',
    report(digest('a'), [
      finding('CVE-TEST-003', 'other-package')
    ]));

  assert.equal(f.run().status, 78);

  const result = f.read('security-qualification.json');

  assert.equal(result.introduced, 1);
  assert.equal(result.securityQualification, 'HOLD_FOR_REVIEW');
});

test('no remediation benefit requires review', t => {
  const f = fixture(t);

  for (const image of f.build.images) {
    f.write(`${image.component}-baseline.json`,
      report(digest('d'), []));
  }

  assert.equal(f.run().status, 78);

  assert.equal(
    f.read('security-qualification.json').resolved,
    0
  );
});

const invalidCases = [
  ['incorrect candidate identity', f => {
    f.write('python-runtime-candidate.json',
      report(digest('e'), []));
  }],
  ['missing candidate report', f => {
    fs.unlinkSync(path.join(
      f.directory, 'python-runtime-candidate.json'
    ));
  }],
  ['missing baseline report', f => {
    fs.unlinkSync(path.join(
      f.directory, 'reference-service-baseline.json'
    ));
  }],
  ['malformed scan schema', f => {
    const r = report(digest('a'), []);
    r.SchemaVersion = 1;
    f.write('python-runtime-candidate.json', r);
  }],
  ['empty scan results', f => {
    const r = report(digest('a'), []);
    r.Results = [];
    f.write('python-runtime-candidate.json', r);
  }],
  ['missing database snapshot', f => {
    fs.unlinkSync(path.join(
      f.directory, 'database-snapshot.json'
    ));
  }],
  ['invalid database digest', f => {
    f.write('database-snapshot.json', {
      schema_version: 1,
      databaseSha256: 'invalid'
    });
  }],
  ['duplicate affected component', f => {
    f.build.images.push(f.build.images[0]);
    f.write('build.json', f.build);
  }],
  ['unsupported affected component', f => {
    f.build.images[0].component = 'unknown';
    f.write('build.json', f.build);
  }],
  ['empty affected scope', f => {
    f.build.images = [];
    f.write('build.json', f.build);
  }],
  ['failed build', f => {
    f.build.buildExecution = 'FAILED';
    f.write('build.json', f.build);
  }],
  ['failed runtime smoke validation', f => {
    f.build.images[0].runtimeSmokeValidation = 'FAILED';
    f.write('build.json', f.build);
  }],
  ['failed package validation', f => {
    f.build.images[0].installedPackageValidation = 'FAILED';
    f.write('build.json', f.build);
  }],
  ['incorrect platform', f => {
    f.build.images[0].platform = 'linux/amd64';
    f.write('build.json', f.build);
  }],
  ['incorrect identity type', f => {
    f.build.images[0].identityType = 'manifest-digest';
    f.write('build.json', f.build);
  }],
  ['incorrect execution mode', f => {
    f.build.mode = 'PRODUCTION';
    f.write('build.json', f.build);
  }]
];

for (const key of [
  'prAuthorized',
  'mergeAuthorized',
  'publicationAuthorized',
  'deploymentAuthorized',
  'issueClosureAuthorized'
]) {
  invalidCases.push([`unauthorized ${key}`, f => {
    f.build[key] = true;
    f.write('build.json', f.build);
  }]);
}

for (const [name, mutate] of invalidCases) {
  test(`reject ${name}`, t => {
    const f = fixture(t);
    mutate(f);

    const execution = f.run();

    assert.equal(typeof execution.status, 'number');
    assert.notEqual(execution.status, 0);

    assert.ok(!fs.existsSync(path.join(
      f.directory, 'security-qualification.json'
    )));
  });
}

test('existing qualification evidence cannot be overwritten', t => {
  const f = fixture(t);

  f.write('security-qualification.json', {
    retained: true
  });

  assert.notEqual(f.run().status, 0);

  assert.deepEqual(
    f.read('security-qualification.json'),
    { retained: true }
  );
});
