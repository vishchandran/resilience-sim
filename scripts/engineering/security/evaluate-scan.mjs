import fs from 'node:fs';
import assert from 'node:assert/strict';

const [stage, reportPath] = process.argv.slice(2);

assert.ok(['engineering', 'publication'].includes(stage));
assert.ok(reportPath);

const policy = JSON.parse(
  fs.readFileSync('config/security/vulnerability-policy.json', 'utf8')
);

assert.equal(policy.schema_version, 1);
assert.equal(policy.automatic_exclusions_allowed, false);
assert.equal(policy.engineering.vulnerability_findings, 'report');
assert.equal(policy.engineering.scanner_failure, 'block');

const report = JSON.parse(fs.readFileSync(reportPath, 'utf8'));

assert.equal(report.SchemaVersion, 2);
assert.equal(report.ArtifactType, 'container_image');
assert.ok(Array.isArray(report.Results));
assert.ok(report.Results.length > 0);

const counts = Object.fromEntries(
  policy.scan_severities.map(severity => [severity, 0])
);

let blocked = 0;

for (const result of report.Results) {
  const findings = result.Vulnerabilities ?? [];
  assert.ok(Array.isArray(findings));

  for (const finding of findings) {
    assert.ok(finding.VulnerabilityID);
    const severity = finding.Severity;
    assert.ok(Object.hasOwn(counts, severity));

    counts[severity]++;

    const rule = policy.publication[severity];
    assert.ok([
      'block',
      'block_if_fix_identified_else_require_approval',
      'require_remediation_tracking',
      'require_assessment'
    ].includes(rule));

    console.log(JSON.stringify({
      id: finding.VulnerabilityID,
      package: finding.PkgName,
      severity,
      installed: finding.InstalledVersion,
      fixed: finding.FixedVersion || 'Unavailable',
      release_rule: rule
    }));

    if (stage === 'publication') blocked++;
  }
}

console.log('Stage:', stage);
console.log('Findings:', JSON.stringify(counts));

if (blocked > 0) {
  console.error(`BLOCKED: ${blocked} unresolved findings`);
  process.exitCode = 1;
} else {
  console.log('PASS: Security evaluation completed');
}
