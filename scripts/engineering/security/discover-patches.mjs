import fs from 'node:fs';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';

const inventory = JSON.parse(
  fs.readFileSync('config/security/remediation-candidates.json')
);

const bases = JSON.parse(
  fs.readFileSync('config/security/base-images.json')
);

assert.equal(inventory.schema_version, 1);
assert.equal(inventory.platform, 'linux/arm64');

const output = process.argv[2] ||
  'security-reports/patch-discovery.json';

function execute(command, args) {
  const result = spawnSync(command, args, {
    encoding: 'utf8',
    timeout: 300000,
    maxBuffer: 10 * 1024 * 1024
  });

  if (result.error || result.status !== 0) {
    throw new Error(
      result.error?.message ||
      result.stderr?.trim() ||
      `${command} failed: ${result.status}`
    );
  }

  return result.stdout.trim();
}

function resolveArm64(reference) {
  const manifest = JSON.parse(
    execute('docker', [
      'buildx', 'imagetools', 'inspect',
      '--raw', reference
    ])
  );

  if (!Array.isArray(manifest.manifests)) {
    assert.ok(
      manifest.config?.digest && Array.isArray(manifest.layers),
      `Unsupported manifest format: ${reference}`
    );

    assert.match(
      reference,
      /@sha256:[a-f0-9]{64}$/,
      `Single-platform reference must be immutable: ${reference}`
    );

    execute('docker', [
      'pull', '--platform', 'linux/arm64', reference
    ]);

    const platform = execute('docker', [
      'image', 'inspect',
      '--format', '{{.Os}}/{{.Architecture}}',
      reference
    ]);

    assert.equal(platform, 'linux/arm64');

    return reference.split('@')[1];
  }

  const matches = manifest.manifests.filter(
    item =>
      item.platform?.os === 'linux' &&
      item.platform?.architecture === 'arm64'
  );

  assert.equal(
    matches.length, 1,
    `Expected one ARM64 manifest: ${reference}`
  );

  assert.match(
    matches[0].digest, /^sha256:[a-f0-9]{64}$/
  );

  return matches[0].digest;
}

const results = [];

for (const candidate of inventory.candidates) {
  console.log(`Checking ${candidate.id}`);

  try {
    const reference =
      candidate.source === 'base-image-inventory'
        ? bases.images.find(
            image => image.id === candidate.base_image_id
          )?.reference
        : candidate.reference;

    assert.ok(reference);
    assert.match(reference, /@sha256:[a-f0-9]{64}$/);

    const upstreamTag = reference.split('@')[0];

    const approvedDigest = resolveArm64(reference);
    const upstreamDigest = resolveArm64(upstreamTag);

    execute('docker', [
      'pull', '--platform', inventory.platform, reference
    ]);

    const packageOutput = execute('docker', [
      'run', '--rm',
      '--platform', inventory.platform,
      '--user', '0:0',
      '--entrypoint', '/bin/sh',
      reference,
      '-ec',
      'apk update >&2; apk version -l "<"'
    ]);

    const packageUpdates = packageOutput
      .split('\n')
      .map(line => line.trim())
      .filter(line => /\s<\s/.test(line));

    const result = {
      id: candidate.id,
      reference,
      approvedDigest,
      upstreamDigest,
      imageUpdateAvailable:
        approvedDigest !== upstreamDigest,
      packageUpdates,
      affectedIssues: candidate.affected_issues,
      status: 'CHECKED'
    };

    results.push(result);

    console.log(JSON.stringify(result, null, 2));

  } catch (error) {
    results.push({
      id: candidate.id,
      status: 'CHECK_FAILED',
      error: error.message
    });

    console.error(
      `FAILED: ${candidate.id}: ${error.message}`
    );
  }
}

const report = {
  schema_version: 1,
  checked_at: new Date().toISOString(),
  platform: inventory.platform,
  results
};

fs.mkdirSync(
  new URL('.', `file://${process.cwd()}/${output}`),
  { recursive: true }
);

fs.writeFileSync(
  output,
  JSON.stringify(report, null, 2) + '\n'
);

const failures = results.filter(
  result => result.status === 'CHECK_FAILED'
);

console.log(`Candidates checked: ${results.length}`);
console.log(`Check failures: ${failures.length}`);
console.log(`Evidence: ${output}`);

if (failures.length > 0) {
  process.exitCode = 1;
}
