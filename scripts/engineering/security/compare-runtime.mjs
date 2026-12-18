import fs from 'node:fs';
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';

export function extractFindings(report) {
  assert.equal(report.SchemaVersion, 2);
  assert.equal(report.ArtifactType, 'container_image');
  assert.ok(Array.isArray(report.Results));
  assert.ok(report.Results.length > 0);

  return report.Results.flatMap(target => {
    assert.ok(target.Class);
    assert.ok(target.Type);

    return (target.Vulnerabilities || []).map(item => {
      assert.ok(item.VulnerabilityID);
      assert.ok(item.PkgName);
      assert.ok(item.Severity);

      return JSON.stringify([
        target.Class,
        target.Type,
        item.VulnerabilityID,
        item.PkgName,
        item.PkgPath || '',
        item.Severity
      ]);
    });
  });
}

function difference(left, right) {
  const counts = new Map();

  for (const item of right) {
    counts.set(item, (counts.get(item) || 0) + 1);
  }

  return left.filter(item => {
    const count = counts.get(item) || 0;

    if (count === 0) return true;

    counts.set(item, count - 1);
    return false;
  });
}

export function compare(image, baseline, candidate) {
  const before = extractFindings(baseline);
  const after = extractFindings(candidate);

  return {
    image,
    baseline: before.length,
    candidate: after.length,
    resolved: difference(before, after).length,
    introduced: difference(after, before).length,
    publicationGate: after.length ? 'BLOCKED' : 'PASS'
  };
}

export function decide(results) {
  assert.ok(Array.isArray(results));
  assert.ok(results.length > 0);

  for (const item of results) {
    for (const key of [
      'baseline', 'candidate', 'resolved', 'introduced'
    ]) {
      assert.ok(Number.isInteger(item[key]));
      assert.ok(item[key] >= 0);
    }

    assert.equal(
      item.baseline - item.resolved + item.introduced,
      item.candidate
    );
  }

  if (results.some(item => item.introduced > 0)) {
    return 'HOLD_FOR_REVIEW';
  }

  if (results.some(item => item.resolved > 0)) {
    return 'PROPOSE_RUNTIME_REMEDIATION';
  }

  return 'MONITOR_NO_ADDITIONAL_BENEFIT';
}

function main() {
  const directory = process.argv[2]
    || 'security-reports/regression';

  const output = `${directory}/runtime-comparison.json`;

  fs.rmSync(output, { force: true });

  try {
    const results = [];

    for (const image of [
      'reference-service',
      'python-runtime'
    ]) {
      const baseline = JSON.parse(fs.readFileSync(
        `${directory}/${image}-baseline.json`, 'utf8'
      ));

      const candidate = JSON.parse(fs.readFileSync(
        `${directory}/${image}-candidate.json`, 'utf8'
      ));

      results.push(compare(image, baseline, candidate));
    }

    const decision = decide(results);

    const report = {
      schema_version: 1,
      results,
      decision,
      functionalRegressionRequired: true,
      humanApprovalRequired: true,
      publicationAuthorized: false,
      issueClosureAuthorized: false
    };

    fs.writeFileSync(
      output,
      JSON.stringify(report, null, 2) + '\n'
    );

    console.log(JSON.stringify(report, null, 2));
    console.log('PASS: Runtime decision engine');

  } catch (error) {
    fs.writeFileSync(output, JSON.stringify({
      schema_version: 1,
      decision: 'VALIDATION_FAILED',
      error: error.message,
      publicationAuthorized: false,
      issueClosureAuthorized: false
    }, null, 2) + '\n');

    console.error(error.message);
    process.exitCode = 1;
  }
}

if (process.argv[1] &&
    import.meta.url === pathToFileURL(process.argv[1]).href) {
  main();
}
