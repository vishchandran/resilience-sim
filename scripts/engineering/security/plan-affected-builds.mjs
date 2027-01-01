import assert from 'node:assert/strict';

const NAME = /^[a-z0-9][a-z0-9-]*$/;

export function planAffectedBuilds(input) {
  assert.equal(input.schema_version, 1);
  assert.equal(input.platform, 'linux/arm64');

  assert.ok(Array.isArray(input.components));
  assert.ok(input.components.length > 0);
  assert.ok(Array.isArray(input.affected));

  const components = new Map();

  for (const component of input.components) {
    assert.equal(typeof component.name, 'string');
    assert.match(component.name, NAME);

    assert.ok(
      !components.has(component.name),
      'Duplicate component'
    );

    assert.ok(Array.isArray(component.buildDependencies));
    assert.ok(Array.isArray(component.regressionChecks));

    for (const check of component.regressionChecks) {
      assert.equal(typeof check, 'string');
      assert.match(check, NAME);
    }

    components.set(component.name, component);
  }

  for (const component of components.values()) {
    for (const dependency of component.buildDependencies) {
      assert.ok(
        components.has(dependency),
        `Unknown build dependency: ${dependency}`
      );
    }
  }

  const visited = new Set();
  const visiting = new Set();
  const ordered = [];

  function visit(name) {
    assert.ok(
      !visiting.has(name),
      'Circular build dependency'
    );

    if (visited.has(name)) return;

    visiting.add(name);

    const dependencies = [
      ...components.get(name).buildDependencies
    ].sort();

    for (const dependency of dependencies) {
      visit(dependency);
    }

    visiting.delete(name);
    visited.add(name);
    ordered.push(name);
  }

  for (const name of [...components.keys()].sort()) {
    visit(name);
  }

  const affected = new Set();

  for (const name of input.affected) {
    assert.ok(
      components.has(name),
      `Unknown affected component: ${name}`
    );

    affected.add(name);
  }

  const directlyAffected = [...affected].sort();

  // Propagate build impact to dependent components.
  for (const name of ordered) {
    const component = components.get(name);

    if (component.buildDependencies.some(
      dependency => affected.has(dependency)
    )) {
      affected.add(name);
    }
  }

  const rebuild = ordered.filter(
    name => affected.has(name)
  );

  const retain = ordered.filter(
    name => !affected.has(name)
  );

  // Build prerequisites may require materialization,
  // even when they do not require rebuilding.
  const prerequisites = new Set();

  function collectPrerequisites(name) {
    for (const dependency of
      components.get(name).buildDependencies) {

      if (prerequisites.has(dependency)) continue;

      prerequisites.add(dependency);
      collectPrerequisites(dependency);
    }
  }

  for (const name of rebuild) {
    collectPrerequisites(name);
  }

  const materialize = ordered.filter(
    name => prerequisites.has(name) &&
      !affected.has(name)
  );

  // Regression coverage remains independent of
  // the optimized build scope.
  const regression = new Set();

  if (rebuild.length > 0) {
    for (const component of components.values()) {
      for (const check of component.regressionChecks) {
        regression.add(check);
      }
    }
  }

  return {
    schema_version: 1,
    platform: input.platform,
    directlyAffected,
    rebuild,
    retain,
    materialize,
    regressionChecks: [...regression].sort(),
    qualificationRequired: rebuild.length > 0,
    executionAuthorized: false,
    prAuthorized: false,
    publicationAuthorized: false,
    deploymentAuthorized: false
  };
}
