import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';

import {
  extractRuntimeFindings,
  planOperationalRemediation
} from './plan-operational-remediation.mjs';

const args = process.argv.slice(2);

assert.equal(args.length, 4);

const [
  discoveryFile,
  reportsDirectory,
  outputFile,
  mode
] = args;

assert.ok(['HISTORICAL_REPLAY', 'WORKFLOW_PLANNING'].includes(mode));

const discovery = JSON.parse(
  fs.readFileSync(discoveryFile, 'utf8')
);

const reportNames = {
  'python-runtime': [
    'python-runtime.json'
  ],
  'reference-service': [
    'reference-service-0.1.0.json',
    'reference-service.json'
  ],
  'validation-probe': [
    'validation-probe.json'
  ]
};

const findings = [];
const reportEvidence = [];
const missingComponents = [];

for (const [component, names] of Object.entries(reportNames)) {
  const matches = names
    .map(name => path.join(reportsDirectory, name))
    .filter(file => fs.existsSync(file));

  assert.ok(
    matches.length <= 1,
    `Ambiguous security reports for ${component}`
  );

  if (!matches.length) {
    missingComponents.push(component);
    continue;
  }

  const file = matches[0];

  assert.ok(fs.lstatSync(file).isFile());

  const bytes = fs.readFileSync(file);
  const report = JSON.parse(bytes.toString('utf8'));

  const extracted = extractRuntimeFindings(component, report);

  findings.push(...extracted);

  reportEvidence.push({
    component,
    filename: path.basename(file),
    imageIdentity: report.Metadata.ImageID,
    reportSha256: createHash('sha256')
      .update(bytes)
      .digest('hex'),
    findingCount: extracted.length
  });
}

assert.ok(reportEvidence.length > 0, 'No supported runtime reports');

const plan = planOperationalRemediation({
  schema_version: 1,
  platform: 'linux/arm64',
  discovery,
  findings
});

const materialCandidates = plan.packageCandidates.map(candidate => {
  const material = {
    platform: 'linux/arm64',
    baseReference: candidate.baseReference,
    packageName: candidate.packageName,
    packageVersion: candidate.packageVersion,
    components: candidate.components
  };

  return {
    ...material,
    preliminaryFingerprint: createHash('sha256')
      .update(JSON.stringify(material))
      .digest('hex'),
    fingerprintType: 'DISCOVERY_CANDIDATE_ONLY',
    packageBytesVerified: false,
    materialBuildDefinitionVerified: false,
    repositorySnapshotVerified: false,
    executionAuthorized: false
  };
});

const result = {
  schema_version: 1,
  mode,
  reportEvidence,
  missingComponents,
  coverageComplete: missingComponents.length === 0,
  currentScanVerified: false,
  findings,
  plan,
  operationalDecision: missingComponents.length > 0
    ? 'HOLD_INCOMPLETE_MONITORING_COVERAGE'
    : plan.decision,
  buildSuppressionAuthorized: false,
  materialCandidates,
  executionAuthorized: false,
  rebuildAuthorized: false,
  prAuthorized: false,
  mergeAuthorized: false,
  publicationAuthorized: false,
  deploymentAuthorized: false,
  issueClosureAuthorized: false
};

fs.writeFileSync(
  outputFile,
  JSON.stringify(result, null, 2) + '\n',
  { flag: 'wx' }
);

console.log(`Operational decision: ${plan.decision}`);
console.log(`Finding records: ${plan.uniqueFindingRecords}`);
console.log(`Package candidates: ${plan.packageCandidates.length}`);
console.log(`Affected components: ${plan.affectedComponents.join(', ')}`);
console.log(`Missing report components: ${missingComponents.join(', ') || 'NONE'}`);
console.log('Execution authorization: FALSE');
