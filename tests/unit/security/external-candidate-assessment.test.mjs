import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
import test from 'node:test';
import { spawnSync } from 'node:child_process';

const wrapper = fs.readFileSync(
  'scripts/engineering/security/assess-external-candidates.sh',
  'utf8'
);

const blocks = [...wrapper.matchAll(
  /<<['"]?JS['"]?[^\n]*\n([\s\S]*?)^JS$/gm
)].filter(block =>
  block[1].includes('const mapping = read')
);

assert.equal(blocks.length, 1);

const validation = blocks[0][1];

const digest = value =>
  'sha256:' + value.repeat(64);

const discovery = {
  id: 'candidate',
  registry_digest: digest('a'),
  arm64_manifest_digest: digest('b'),
  configuration_digest: digest('c')
};

const mapping = {
  ...discovery,
  docker_image_id: digest('a'),
  scanner_image_id: digest('c'),
  platform: 'linux/arm64',
  verified: true
};

const report = {
  SchemaVersion: 2,
  ArtifactType: 'container_image',
  Results: [{
    Target: 'fixture',
    Vulnerabilities: [{ VulnerabilityID: 'TEST-001' }]
  }]
};

function validate({
  changes = {},
  scan = report,
  gate = 1,
  accepted = true
} = {}) {
  const directory = fs.mkdtempSync(
    path.join(os.tmpdir(), 'qualification-test-')
  );

  try {
    const write = (name, value) =>
      fs.writeFileSync(
        path.join(directory, name),
        JSON.stringify(value)
      );

    write('discovery.json', {
      candidates: [discovery]
    });

    write('candidate-identity-mapping.json', {
      ...mapping,
      ...changes
    });

    write('candidate.json', scan);

    const result = spawnSync(
      process.execPath,
      [
        '--input-type=module',
        '-',
        directory,
        'candidate',
        String(gate)
      ],
      {
        input: validation,
        encoding: 'utf8'
      }
    );

    assert.ifError(result.error);

    if (accepted) {
      assert.equal(result.status, 0, result.stderr);
    } else {
      assert.notEqual(result.status, 0);
      assert.match(result.stderr, /AssertionError/);
    }

  } finally {
    fs.rmSync(directory, {
      recursive: true,
      force: true
    });
  }
}

for (const [name, id] of [
  ['registry index', digest('a')],
  ['ARM64 manifest', digest('b')],
  ['configuration', digest('c')]
]) {
  test(`Accept Docker ${name} identity`, () => {
    validate({
      changes: { docker_image_id: id }
    });
  });
}

for (const field of [
  'docker_image_id',
  'scanner_image_id',
  'registry_digest',
  'arm64_manifest_digest',
  'configuration_digest'
]) {
  test(`Reject incorrect ${field}`, () => {
    validate({
      changes: { [field]: digest('f') },
      accepted: false
    });
  });
}

test('Reject incorrect platform', () => {
  validate({
    changes: { platform: 'linux/amd64' },
    accepted: false
  });
});

test('Reject unverified identity', () => {
  validate({
    changes: { verified: false },
    accepted: false
  });
});

test('Accept consistent blocked gate', () => {
  validate();
});

test('Reject successful gate with findings', () => {
  validate({
    gate: 0,
    accepted: false
  });
});

test('Accept successful gate without findings', () => {
  validate({
    gate: 0,
    scan: {
      ...report,
      Results: [{
        Target: 'fixture',
        Vulnerabilities: []
      }]
    }
  });
});

test('Reject blocked gate without findings', () => {
  validate({
    gate: 1,
    scan: {
      ...report,
      Results: [{
        Target: 'fixture',
        Vulnerabilities: []
      }]
    },
    accepted: false
  });
});

test('Reject incorrect artifact type', () => {
  validate({
    scan: {
      ...report,
      ArtifactType: 'filesystem'
    },
    accepted: false
  });
});

test('Reject empty scan results', () => {
  validate({
    scan: {
      ...report,
      Results: []
    },
    accepted: false
  });
});
