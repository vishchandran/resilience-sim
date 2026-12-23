import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
import test from 'node:test';
import { execFileSync, spawnSync } from 'node:child_process';

import {
  parseVersion,
  compareVersions,
  selectRelease,
  classifyChange
} from '../../../scripts/engineering/security/discover-external-candidates.mjs';

const inventory = JSON.parse(fs.readFileSync(
  'config/security/external-qualification-candidates.json',
  'utf8'
));

const wrapper = fs.readFileSync(
  'scripts/engineering/security/assess-external-candidates.sh',
  'utf8'
);

const blocks = [...wrapper.matchAll(
  /<<['"]?JS['"]?[^\n]*\n([\s\S]*?)^JS$/gm
)];

const inputBlocks = blocks.filter(block =>
  block[1].includes('const rows = [];')
);

assert.equal(inputBlocks.length, 1);

const validation = inputBlocks[0][1];

const commit = execFileSync(
  'git', ['rev-parse', 'HEAD'],
  { encoding: 'utf8' }
).trim();

const digest = value =>
  'sha256:' + value.repeat(64);

function fixture(candidate) {
  return {
    id: candidate.id,
    baseline_version: candidate.baseline_version,
    baseline_reference: candidate.baseline_reference,
    selected_version: candidate.baseline_version,
    reference: candidate.baseline_reference,
    registry_digest: candidate.baseline_reference.split('@')[1],
    arm64_manifest_digest: digest('a'),
    configuration_digest: digest('b'),
    status: 'DISCOVERED',
    security_assessment: 'PENDING',
    publication_authorized: false
  };
}

function validate({
  failures = [],
  mutate = () => {},
  accepted = true
} = {}) {
  const directory = fs.mkdtempSync(
    path.join(os.tmpdir(), 'external-discovery-test-')
  );

  try {
    const discovery = {
      schema_version: 1,
      platform: 'linux/arm64',
      source_commit: commit,
      publication_authorized: false,
      deployment_authorized: false,
      automatic_remediation_authorized: false,
      issue_closure_authorized: false,
      candidates: inventory.candidates.map(candidate =>
        failures.includes(candidate.id)
          ? {
              id: candidate.id,
              status: 'DISCOVERY_FAILED',
              error: 'Controlled upstream failure',
              publication_authorized: false
            }
          : fixture(candidate)
      )
    };

    mutate(discovery);

    for (const [name, value] of [
      ['inventory.json', inventory],
      ['discovery.json', discovery]
    ]) {
      fs.writeFileSync(
        path.join(directory, name),
        JSON.stringify(value)
      );
    }

    fs.writeFileSync(
      path.join(directory, 'source-commit.txt'),
      commit + '\n'
    );

    const result = spawnSync(
      process.execPath,
      ['--input-type=module', '-', directory],
      {
        input: validation,
        encoding: 'utf8'
      }
    );

    assert.ifError(result.error);

    if (!accepted) {
      assert.notEqual(result.status, 0);
      assert.match(result.stderr, /AssertionError/);
      return;
    }

    assert.equal(result.status, 0, result.stderr);

    const rows = fs.readFileSync(
      path.join(directory, 'candidates.tsv'),
      'utf8'
    ).trim().split('\n').map(row => row.split('\t'));

    assert.equal(rows.length, inventory.candidates.length);

    assert.equal(
      rows.filter(row => row[3] === 'DISCOVERY_FAILED').length,
      failures.length
    );

    assert.equal(
      rows.filter(row => row[3] === 'DISCOVERED').length,
      inventory.candidates.length - failures.length
    );

  } finally {
    fs.rmSync(directory, {
      recursive: true,
      force: true
    });
  }
}

test('Accept complete discovery', () => {
  validate();
});

for (const candidate of inventory.candidates) {
  test(`Isolate ${candidate.id} discovery failure`, () => {
    validate({ failures: [candidate.id] });
  });
}

test('Retain all failed discovery outcomes', () => {
  validate({
    failures: inventory.candidates.map(item => item.id)
  });
});

test('Reject missing candidate', () => {
  validate({
    mutate: report => report.candidates.pop(),
    accepted: false
  });
});

test('Reject duplicate candidate', () => {
  validate({
    mutate: report => {
      report.candidates[1] = report.candidates[0];
    },
    accepted: false
  });
});

test('Reject unauthorized publication', () => {
  validate({
    mutate: report => {
      report.publication_authorized = true;
    },
    accepted: false
  });
});

test('Reject incorrect source commit', () => {
  validate({
    mutate: report => {
      report.source_commit = 'incorrect';
    },
    accepted: false
  });
});

test('Reject unexpected discovery status', () => {
  validate({
    mutate: report => {
      report.candidates[0].status = 'UNKNOWN';
    },
    accepted: false
  });
});

test('Reject mismatched immutable reference', () => {
  validate({
    mutate: report => {
      report.candidates[0].reference =
        'untrusted/image@' + digest('f');
    },
    accepted: false
  });
});

test('Reject malformed discovery failure', () => {
  validate({
    failures: [inventory.candidates[0].id],
    mutate: report => {
      delete report.candidates[0].error;
    },
    accepted: false
  });
});

test('Reject prerelease version', () => {
  assert.equal(parseVersion('3.7.12-rc.1'), null);
});

test('Compare stable versions numerically', () => {
  assert.equal(compareVersions('3.7.10', '3.7.9'), 1);
});

test('Respect release family and stable release policy', () => {
  const candidate = inventory.candidates.find(
    item => item.id === 'loki'
  );

  const release = tag => ({
    tag_name: tag,
    draft: false,
    prerelease: false
  });

  const selected = selectRelease(candidate, [
    release('v4.0.0'),
    release('v3.8.0'),
    release('v3.7.9'),
    release('v3.7.12-rc.1'),
    release('v3.7.12'),
    {
      ...release('v3.7.13'),
      prerelease: true
    },
    {
      ...release('v3.7.14'),
      draft: true
    }
  ]);

  assert.equal(selected.version, '3.7.12');
});

test('Detect replacement digest', () => {
  const candidate = inventory.candidates[0];

  assert.equal(
    classifyChange(
      candidate,
      candidate.baseline_version,
      'replacement'
    ),
    'DIGEST_UPDATE'
  );
});

test('Reassess unchanged immutable reference', () => {
  const candidate = inventory.candidates[0];

  assert.equal(
    classifyChange(
      candidate,
      candidate.baseline_version,
      candidate.baseline_reference
    ),
    'UNCHANGED_REASSESS'
  );
});
