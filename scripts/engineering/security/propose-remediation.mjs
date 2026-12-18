import fs from 'node:fs';
import assert from 'node:assert/strict';

const directory = 'security-reports';

const inventoryPath =
  'config/security/base-images.json';

const inventory = JSON.parse(
  fs.readFileSync(inventoryPath, 'utf8')
);

const report = JSON.parse(
  fs.readFileSync(
    `${directory}/remediation-decisions.json`,
    'utf8'
  )
);

assert.equal(report.schema_version, 1);

const proposals = [];

for (const item of report.decisions) {
  if (![
    'PROPOSE_PARTIAL_REMEDIATION',
    'PROPOSE_COMPLIANT_UPDATE'
  ].includes(item.decision)) {
    console.log(`${item.id}: no proposal required`);
    continue;
  }

  assert.equal(item.publicationAuthorized, false);
  assert.equal(item.issueClosureAuthorized, false);
  assert.equal(item.humanApprovalRequired, true);

  const base = inventory.images.find(
    image => image.id === item.id
  );

  if (!base) {
    console.log(
      `${item.id}: external image requires separate review`
    );
    continue;
  }

  assert.match(
    item.upstream,
    /@sha256:[a-f0-9]{64}$/
  );

  assert.equal(
    base.reference.split('@')[0],
    item.upstream.split('@')[0]
  );

  if (base.reference === item.upstream) {
    console.log(
      `${item.id}: package-only remediation requires review`
    );
    continue;
  }

  const changes = [];

  for (const path of base.dockerfiles) {
    const source = fs.readFileSync(path, 'utf8');

    assert.ok(
      source.includes(`FROM ${base.reference}\n`),
      `Base image mismatch: ${path}`
    );

    changes.push({
      path,
      current: base.reference,
      proposed: item.upstream
    });
  }

  changes.push({
    path: inventoryPath,
    current: base.reference,
    proposed: item.upstream
  });

  proposals.push({
    id: item.id,
    branch: `automation/sec004-${item.id}`,
    decision: item.decision,
    resolvedFindings: item.resolvedFindings,
    remainingFindings: item.remainingFindings,
    publicationGate: item.publicationGate,
    changes,
    regressionRequired: true,
    humanApprovalRequired: true,
    publicationAuthorized: false,
    issueClosureAuthorized: false
  });

  console.log(`${item.id}: proposal generated`);
  console.log(`  Files affected: ${changes.length}`);
  console.log(`  Findings resolved: ${item.resolvedFindings}`);
  console.log(`  Publication: ${item.publicationGate}`);

  for (const change of changes) {
    console.log(`  ${change.path}`);
  }
}

fs.writeFileSync(
  `${directory}/remediation-proposals.json`,
  JSON.stringify({
    schema_version: 1,
    proposals
  }, null, 2) + '\n'
);

console.log(`Total proposals: ${proposals.length}`);
console.log('PASS: Remediation proposal generation');
