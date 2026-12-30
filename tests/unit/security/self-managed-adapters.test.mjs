import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import {
  validateAdapterInput,
  createBuildPlan
} from '../../../scripts/engineering/security/self-managed-adapters.mjs';

const config = JSON.parse(readFileSync(
  new URL(
    '../../../config/security/self-managed-remediation.json',
    import.meta.url
  ),
  'utf8'
));

const hash = `sha256:${'a'.repeat(64)}`;
const image = `example.invalid/image@${hash}`;

const candidate = id =>
  structuredClone(config.candidates.find(c => c.id === id));

const recipe = () => ({
  path: 'infra/build/example/Dockerfile',
  sha256: hash
});

const source = id => ({
  platform: 'linux/arm64',
  source_url: 'https://example.invalid/source.tar.gz',
  source_commit: candidate(id).source_commit,
  source_archive_sha256: hash,
  toolchain: { version: '1.27.5', image },
  dependency_locks: [
    { path: 'go.sum', sha256: hash }
  ],
  recipe: recipe()
});

const derived = () => ({
  platform: 'linux/arm64',
  base_image: image,
  package_manager: 'apk',
  repositories: [{
    id: 'main',
    url: 'https://example.invalid/packages',
    signing_key_sha256: hash,
    index_sha256: hash
  }],
  packages: [{
    name: 'libssl3',
    version: '3.5.10-r0',
    sha256: hash,
    repository_id: 'main'
  }],
  recipe: recipe()
});

const artifact = () => ({
  platform: 'linux/arm64',
  base_image: image,
  artifacts: candidate('grafana')
    .artifact_replacement.required_targets.map(target => ({
      target,
      source_url: 'https://example.invalid/plugin.zip',
      version: '1.2.3',
      sha256: hash,
      signature_sha256: hash,
      signing_key_sha256: hash,
      platform: 'linux/arm64'
    })),
  recipe: recipe()
});

test('source rebuild contract', () => {
  assert(validateAdapterInput('source_rebuild', source('loki')));
});

test('derived image contract', () => {
  assert(validateAdapterInput('derived_image', derived()));
});

test('artifact replacement contract', () => {
  assert(validateAdapterInput('artifact_replacement', artifact()));
});

test('deterministic build plan', () => {
  const c = candidate('loki');
  const inputs = { source_rebuild: source('loki') };
  assert.deepEqual(
    createBuildPlan(c, inputs),
    createBuildPlan(c, inputs)
  );
});

test('build plan grants no execution permissions', () => {
  const plan = createBuildPlan(candidate('loki'), {
    source_rebuild: source('loki')
  });
  assert.equal(plan.execution_authorized, false);
  assert.equal(plan.publication_authorized, false);
  assert.equal(plan.deployment_authorized, false);
  assert.equal(
    plan.verification_status, 'INPUT_DECLARATIONS_ONLY'
  );
});

test('Tempo multi-adapter plan', () => {
  const plan = createBuildPlan(candidate('tempo'), {
    source_rebuild: source('tempo'),
    derived_image: derived()
  });
  assert.equal(plan.stages.length, 2);
});

test('Grafana complete plugin coverage', () => {
  const plan = createBuildPlan(candidate('grafana'), {
    derived_image: derived(),
    artifact_replacement: artifact()
  });
  assert.equal(plan.stages[1].inputs.artifacts.length, 14);
});

test('rejects incomplete plugin coverage', () => {
  const input = artifact();
  input.artifacts.pop();
  assert.throws(() => createBuildPlan(candidate('grafana'), {
    derived_image: derived(),
    artifact_replacement: input
  }));
});

test('rejects missing adapter', () => {
  assert.throws(() => createBuildPlan(candidate('tempo'), {
    source_rebuild: source('tempo')
  }));
});

test('rejects mismatched source commit', () => {
  assert.throws(() => createBuildPlan(candidate('loki'), {
    source_rebuild: source('tempo')
  }));
});

const cases = [
  ['mutable toolchain', 'source_rebuild', () => source('loki'),
    x => x.toolchain.image = 'golang:latest'],
  ['missing dependency lock', 'source_rebuild', () => source('loki'),
    x => x.dependency_locks = []],
  ['unsafe recipe path', 'source_rebuild', () => source('loki'),
    x => x.recipe.path = '../Dockerfile'],
  ['invalid archive hash', 'source_rebuild', () => source('loki'),
    x => x.source_archive_sha256 = 'invalid'],
  ['insecure source URL', 'source_rebuild', () => source('loki'),
    x => x.source_url = 'http://example.invalid/source'],
  ['wrong architecture', 'source_rebuild', () => source('loki'),
    x => x.platform = 'linux/amd64'],
  ['mutable base image', 'derived_image', derived,
    x => x.base_image = 'alpine:latest'],
  ['unpinned package', 'derived_image', derived,
    x => x.packages[0].version = 'latest'],
  ['missing repository key', 'derived_image', derived,
    x => delete x.repositories[0].signing_key_sha256],
  ['unknown package repository', 'derived_image', derived,
    x => x.packages[0].repository_id = 'unknown'],
  ['missing plugin signature', 'artifact_replacement', artifact,
    x => delete x.artifacts[0].signature_sha256],
  ['unsafe plugin destination', 'artifact_replacement', artifact,
    x => x.artifacts[0].target = '../../etc/passwd'],
  ['duplicate plugin destination', 'artifact_replacement', artifact,
    x => x.artifacts.push(x.artifacts[0])]
];

for (const [name, adapter, fixture, mutate] of cases) {
  test(`rejects ${name}`, () => {
    const input = fixture();
    mutate(input);
    assert.throws(() => validateAdapterInput(adapter, input));
  });
}
