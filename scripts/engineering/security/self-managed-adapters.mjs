import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { posix } from 'node:path';

const digest = value =>
  typeof value === 'string' &&
  /^sha256:[a-f0-9]{64}$/.test(value);

const commit = value =>
  typeof value === 'string' &&
  /^[a-f0-9]{40}$/.test(value);

const immutableImage = value =>
  typeof value === 'string' &&
  /^[^\s@]+@sha256:[a-f0-9]{64}$/.test(value);

const text = value =>
  typeof value === 'string' && value.trim().length > 0;

function https(value) {
  assert(text(value), 'Missing source URL');
  const url = new URL(value);
  assert.equal(url.protocol, 'https:');
  assert(!url.username && !url.password);
}

function safeRelativePath(value) {
  assert(text(value));
  assert(!posix.isAbsolute(value));
  assert(!value.includes('\\'));
  assert(!value.split('/').includes('..'));
  assert(!value.includes('\0'));
  assert.equal(posix.normalize(value), value);
  assert.notEqual(value, '.');
}

function unique(items, key) {
  assert.equal(
    new Set(items.map(item => item[key])).size,
    items.length,
    `Duplicate ${key}`
  );
}

function validateRecipe(recipe) {
  assert(recipe);
  safeRelativePath(recipe.path);
  assert(digest(recipe.sha256));
}

function validateSourceRebuild(input) {
  https(input.source_url);
  assert(commit(input.source_commit));
  assert(digest(input.source_archive_sha256));

  assert(text(input.toolchain.version));
  assert(immutableImage(input.toolchain.image));

  assert(Array.isArray(input.dependency_locks));
  assert(input.dependency_locks.length > 0);

  unique(input.dependency_locks, 'path');

  for (const lock of input.dependency_locks) {
    safeRelativePath(lock.path);
    assert(digest(lock.sha256));
  }

  validateRecipe(input.recipe);
}

function validateDerivedImage(input) {
  assert(immutableImage(input.base_image));
  assert(['apk', 'apt'].includes(input.package_manager));

  assert(Array.isArray(input.repositories));
  assert(input.repositories.length > 0);
  unique(input.repositories, 'id');

  for (const repository of input.repositories) {
    assert(text(repository.id));
    https(repository.url);
    assert(digest(repository.signing_key_sha256));
    assert(digest(repository.index_sha256));
  }

  assert(Array.isArray(input.packages));
  assert(input.packages.length > 0);
  unique(input.packages, 'name');

  for (const pkg of input.packages) {
    assert(/^[a-zA-Z0-9][a-zA-Z0-9+._-]*$/.test(pkg.name));
    assert(/^[a-zA-Z0-9][a-zA-Z0-9+.:~_-]*$/.test(pkg.version));
    assert(!['latest', 'stable', 'edge'].includes(pkg.version));
    assert(digest(pkg.sha256));
    assert(input.repositories.some(
      repository => repository.id === pkg.repository_id
    ));
  }

  validateRecipe(input.recipe);
}

function validateArtifactReplacement(input) {
  assert(immutableImage(input.base_image));

  assert(Array.isArray(input.artifacts));
  assert(input.artifacts.length > 0);
  unique(input.artifacts, 'target');

  for (const artifact of input.artifacts) {
    https(artifact.source_url);
    assert(digest(artifact.sha256));
    assert(digest(artifact.signature_sha256));
    assert(digest(artifact.signing_key_sha256));

    assert(text(artifact.version));
    assert(!['latest', 'stable', 'edge'].includes(
      artifact.version
    ));

    safeRelativePath(artifact.target);
    assert.equal(artifact.platform, 'linux/arm64');
  }

  validateRecipe(input.recipe);
}

const validators = {
  source_rebuild: validateSourceRebuild,
  derived_image: validateDerivedImage,
  artifact_replacement: validateArtifactReplacement
};

export function validateAdapterInput(adapter, input) {
  assert(Object.hasOwn(validators, adapter), 'Unknown adapter');
  assert(input && typeof input === 'object');
  assert.equal(input.platform, 'linux/arm64');

  validators[adapter](input);

  return true;
}

function canonical(value) {
  if (Array.isArray(value)) {
    return value.map(canonical);
  }

  if (value !== null && typeof value === 'object') {
    return Object.fromEntries(
      Object.keys(value).sort().map(
        key => [key, canonical(value[key])]
      )
    );
  }

  return value;
}

export function createBuildPlan(candidate, inputs) {
  assert(candidate && text(candidate.id));
  assert(commit(candidate.source_commit));
  assert(immutableImage(candidate.official_baseline_reference));
  assert(Array.isArray(candidate.adapters));
  assert(candidate.adapters.length > 0);
  assert.equal(
    new Set(candidate.adapters).size,
    candidate.adapters.length
  );

  assert.deepEqual(
    Object.keys(inputs).sort(),
    [...candidate.adapters].sort()
  );

  const stages = candidate.adapters.map(adapter => {
    const input = inputs[adapter];

    validateAdapterInput(adapter, input);

    if (adapter === 'source_rebuild') {
      assert.equal(
        input.source_commit,
        candidate.source_commit
      );
    }

    if (adapter === 'artifact_replacement') {
      assert.deepEqual(
        input.artifacts.map(a => a.target).sort(),
        [...candidate.artifact_replacement.required_targets].sort()
      );
    }

    return { adapter, inputs: input };
  });

  const plan = canonical({
    schema_version: 1,
    component: candidate.id,
    platform: 'linux/arm64',
    source_commit: candidate.source_commit,
    official_baseline_reference:
      candidate.official_baseline_reference,
    stages,
    verification_status: 'INPUT_DECLARATIONS_ONLY',
    execution_authorized: false,
    publication_authorized: false,
    deployment_authorized: false
  });

  const hash = createHash('sha256')
    .update(JSON.stringify(plan))
    .digest('hex');

  return {
    ...plan,
    plan_sha256: `sha256:${hash}`
  };
}
