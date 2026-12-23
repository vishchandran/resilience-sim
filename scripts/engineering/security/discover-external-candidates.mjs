import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

import {
  verifyManifest,
  resolveArm64
} from './verify-external-image-identity.mjs';

export function parseVersion(value) {
  if (typeof value !== 'string') return null;

  const match = value.match(
    /^v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/
  );

  if (!match) return null;

  const parts = match.slice(1).map(Number);

  return parts.every(Number.isSafeInteger)
    ? parts
    : null;
}

export function compareVersions(a, b) {
  const left = parseVersion(a);
  const right = parseVersion(b);

  assert.ok(left && right, 'Invalid stable version');

  for (let i = 0; i < 3; i++) {
    if (left[i] !== right[i]) {
      return left[i] > right[i] ? 1 : -1;
    }
  }

  return 0;
}

export function selectRelease(candidate, releases) {
  const family = candidate.release_family.split('.');

  assert.ok(parseVersion(candidate.baseline_version));
  assert.ok(family.length >= 1 && family.length <= 3);
  assert.ok(family.every(x => /^(0|[1-9]\d*)$/.test(x)));

  assert.ok(
    candidate.baseline_version.split('.')
      .slice(0, family.length).join('.') ===
    candidate.release_family
  );

  assert.ok(Array.isArray(releases));

  const eligible = releases
    .filter(release =>
      release.draft === false &&
      release.prerelease === false &&
      parseVersion(release.tag_name)
    )
    .map(release => ({
      version: release.tag_name.replace(/^v/, ''),
      upstream_tag: release.tag_name
    }))
    .filter(release =>
      release.version.split('.')
        .slice(0, family.length).join('.') ===
      candidate.release_family &&
      compareVersions(
        release.version,
        candidate.baseline_version
      ) >= 0
    )
    .sort((a, b) =>
      compareVersions(b.version, a.version)
    );

  return eligible[0] || {
    version: candidate.baseline_version,
    upstream_tag: null
  };
}

function execute(command, args) {
  return execFileSync(command, args, {
    timeout: 120000,
    maxBuffer: 32 * 1024 * 1024
  });
}

function retrieveManifest(reference) {
  return execute('docker', [
    'buildx', 'imagetools', 'inspect',
    '--raw', reference
  ]);
}

function resolveReference(repository, tag) {
  const tagged = `${repository}:${tag}`;

  const digest = execute('docker', [
    'buildx', 'imagetools', 'inspect',
    '--format', '{{.Manifest.Digest}}',
    tagged
  ]).toString().trim();

  assert.match(digest, /^sha256:[a-f0-9]{64}$/);

  const reference = `${repository}@${digest}`;

  const manifest = verifyManifest(
    retrieveManifest(reference),
    digest
  );

  const arm64 = resolveArm64(manifest, digest);

  assert.match(arm64, /^sha256:[a-f0-9]{64}$/);

  const platformManifest = verifyManifest(
    retrieveManifest(`${repository}@${arm64}`),
    arm64
  );

  assert.match(
    platformManifest.config?.digest,
    /^sha256:[a-f0-9]{64}$/
  );

  return {
    tag: tagged,
    reference,
    registry_digest: digest,
    arm64_manifest_digest: arm64,
    configuration_digest: platformManifest.config.digest,
    platform_confirmation: 'PULL_AND_INSPECT_REQUIRED'
  };
}

function retrieveReleases(repository) {
  const pages = JSON.parse(
    execute('gh', [
      'api',
      '--paginate',
      '--slurp',
      `repos/${repository}/releases?per_page=100`
    ]).toString()
  );

  assert.ok(Array.isArray(pages));
  assert.ok(pages.every(Array.isArray));

  return pages.flat();
}

export function classifyChange(candidate, version, reference) {
  const comparison = compareVersions(
    version,
    candidate.baseline_version
  );

  assert.ok(comparison >= 0, 'Downgrade rejected');

  if (comparison > 0) return 'VERSION_UPDATE';

  return reference !== candidate.baseline_reference
    ? 'DIGEST_UPDATE'
    : 'UNCHANGED_REASSESS';
}

function validateInventory(inventory) {
  assert.equal(inventory.schema_version, 1);
  assert.equal(inventory.platform, 'linux/arm64');

  assert.equal(
    inventory.purpose,
    'external-image-qualification'
  );

  for (const field of [
    'publication_authorized',
    'deployment_authorized',
    'automatic_remediation_authorized',
    'issue_closure_authorized'
  ]) {
    assert.equal(inventory[field], false);
  }

  assert.ok(inventory.candidates.length > 0);

  const ids = new Set();

  for (const candidate of inventory.candidates) {
    assert.match(candidate.id, /^[a-z0-9-]+$/);
    assert.ok(!ids.has(candidate.id));
    ids.add(candidate.id);

    assert.match(
      candidate.upstream_repository,
      /^[a-zA-Z0-9_.-]+\/[a-zA-Z0-9_.-]+$/
    );

    assert.match(
      candidate.image_repository,
      /^[a-z0-9][a-z0-9./_-]+$/
    );

    assert.ok(
      candidate.baseline_reference.startsWith(
        candidate.image_repository + '@'
      )
    );

    assert.match(
      candidate.baseline_reference,
      /@sha256:[a-f0-9]{64}$/
    );

    assert.equal(candidate.stable_releases_only, true);
    assert.equal(candidate.qualification_status, 'PENDING');

    selectRelease(candidate, []);
  }
}

function main() {
  const output = process.argv[2];

  assert.ok(output, 'Evidence output required');

  const inventory = JSON.parse(fs.readFileSync(
    'config/security/external-qualification-candidates.json',
    'utf8'
  ));

  validateInventory(inventory);

  const results = [];

  for (const candidate of inventory.candidates) {
    console.log(`Discovering: ${candidate.id}`);

    try {
      const releases = retrieveReleases(
        candidate.upstream_repository
      );

      const selected = selectRelease(candidate, releases);

      const tag = candidate.id === 'prometheus'
        ? `v${selected.version}`
        : selected.version;

      const resolved = resolveReference(
        candidate.image_repository,
        tag
      );

      const result = {
        id: candidate.id,
        baseline_version: candidate.baseline_version,
        baseline_reference: candidate.baseline_reference,
        selected_version: selected.version,
        upstream_tag: selected.upstream_tag,
        releases_examined: releases.length,
        ...resolved,
        change: classifyChange(
          candidate,
          selected.version,
          resolved.reference
        ),
        status: 'DISCOVERED',
        security_assessment: 'PENDING',
        engineering_issue: candidate.engineering_issue,
        publication_authorized: false
      };

      results.push(result);

      console.log(JSON.stringify(result, null, 2));

    } catch (error) {
      results.push({
        id: candidate.id,
        status: 'DISCOVERY_FAILED',
        error: error.message,
        publication_authorized: false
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
    source_commit: execute(
      'git', ['rev-parse', 'HEAD']
    ).toString().trim(),
    candidates: results,
    publication_authorized: false,
    deployment_authorized: false,
    automatic_remediation_authorized: false,
    issue_closure_authorized: false
  };

  fs.mkdirSync(path.dirname(output), {
    recursive: true
  });

  fs.writeFileSync(
    output,
    JSON.stringify(report, null, 2) + '\n'
  );

  const failures = results.filter(
    item => item.status === 'DISCOVERY_FAILED'
  );

  console.log(`Candidates: ${results.length}`);
  console.log(`Discovery failures: ${failures.length}`);
  console.log(`Evidence: ${output}`);

  if (failures.length) process.exitCode = 2;
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(process.argv[1]).href
) {
  main();
}
