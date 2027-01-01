import test from 'node:test';
import assert from 'node:assert/strict';

import {
  planAffectedBuilds
} from '../../../scripts/engineering/security/plan-affected-builds.mjs';

function input(affected = []) {
  return {
    schema_version: 1,
    platform: 'linux/arm64',
    affected,
    components: [
      {
        name: 'python-runtime',
        buildDependencies: [],
        regressionChecks: ['runtime']
      },
      {
        name: 'reference-service',
        buildDependencies: ['python-runtime'],
        regressionChecks: ['reference-service']
      },
      {
        name: 'validation-probe',
        buildDependencies: [],
        regressionChecks: ['gateway', 'ciam']
      },
      {
        name: 'postgresql',
        buildDependencies: [],
        regressionChecks: ['postgresql']
      }
    ]
  };
}

test('no affected components: no rebuild', () => {
  const result = planAffectedBuilds(input());

  assert.deepEqual(result.rebuild, []);
  assert.equal(result.retain.length, 4);
  assert.deepEqual(result.regressionChecks, []);
});

test('runtime impact propagates to dependent service', () => {
  const result = planAffectedBuilds(
    input(['python-runtime'])
  );

  assert.deepEqual(result.rebuild, [
    'python-runtime',
    'reference-service'
  ]);
});

test('SQLite scenario rebuilds two affected components', () => {
  const result = planAffectedBuilds(input([
    'python-runtime',
    'reference-service'
  ]));

  assert.deepEqual(result.rebuild, [
    'python-runtime',
    'reference-service'
  ]);

  assert.deepEqual(result.retain, [
    'postgresql',
    'validation-probe'
  ]);
});

test('service-only impact retains unaffected runtime', () => {
  const result = planAffectedBuilds(
    input(['reference-service'])
  );

  assert.deepEqual(result.rebuild, [
    'reference-service'
  ]);

  assert.deepEqual(result.materialize, [
    'python-runtime'
  ]);
});

test('PostgreSQL-only impact remains isolated', () => {
  const result = planAffectedBuilds(
    input(['postgresql'])
  );

  assert.deepEqual(result.rebuild, ['postgresql']);
});

test('full regression coverage retained', () => {
  const result = planAffectedBuilds(
    input(['python-runtime'])
  );

  assert.deepEqual(result.regressionChecks, [
    'ciam',
    'gateway',
    'postgresql',
    'reference-service',
    'runtime'
  ]);
});

test('unknown affected component rejected', () => {
  assert.throws(() => planAffectedBuilds(
    input(['unknown'])
  ));
});

test('unknown build dependency rejected', () => {
  const value = input(['python-runtime']);

  value.components[0].buildDependencies = ['unknown'];

  assert.throws(() => planAffectedBuilds(value));
});

test('circular dependency rejected', () => {
  const value = input(['python-runtime']);

  value.components[0].buildDependencies = [
    'reference-service'
  ];

  assert.throws(() => planAffectedBuilds(value));
});

test('duplicate component rejected', () => {
  const value = input();

  value.components.push(value.components[0]);

  assert.throws(() => planAffectedBuilds(value));
});

test('duplicate affected findings do not duplicate builds', () => {
  const result = planAffectedBuilds(input([
    'python-runtime',
    'python-runtime'
  ]));

  assert.equal(result.rebuild.length, 2);
});

test('component order does not alter plan', () => {
  const value = input(['python-runtime']);
  const expected = planAffectedBuilds(value);

  value.components.reverse();

  assert.deepEqual(
    planAffectedBuilds(value),
    expected
  );
});

test('unsupported architecture rejected', () => {
  const value = input();

  value.platform = 'linux/amd64';

  assert.throws(() => planAffectedBuilds(value));
});

test('build planning does not authorize execution', () => {
  const result = planAffectedBuilds(
    input(['python-runtime'])
  );

  for (const field of [
    'executionAuthorized',
    'prAuthorized',
    'publicationAuthorized',
    'deploymentAuthorized'
  ]) {
    assert.equal(result[field], false);
  }
});
