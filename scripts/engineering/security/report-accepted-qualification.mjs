import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';

import {
  readAcceptedQualifications
} from './read-accepted-qualification.mjs';

const output = process.argv[2];

assert.ok(output, 'Output path required');

const inventory = readAcceptedQualifications(
  process.cwd()
);

const records = inventory.records.map(record => ({
  ...record,
  monitoringStatus: 'CURRENT_SCAN_NOT_VERIFIED',
  historicalQualificationRetained: true,
  artifactAvailability: 'NOT_VERIFIED',
  remediationDecision: record.buildLockMatches
    ? 'RETAIN_HISTORY_PENDING_CURRENT_EVIDENCE'
    : 'REVIEW_CHANGED_BUILD_LOCK',
  rebuildAuthorized: false
}));

const result = {
  schema_version: 1,
  platform: inventory.platform,
  mode: 'READ_ONLY',
  records,
  currentVulnerabilityClearanceEstablished: false,
  automaticRemediationAuthorized: false,
  executionAuthorized: false,
  prAuthorized: false,
  mergeAuthorized: false,
  publicationAuthorized: false,
  deploymentAuthorized: false,
  issueClosureAuthorized: false
};

fs.mkdirSync(path.dirname(output), {
  recursive: true
});

fs.writeFileSync(
  output,
  JSON.stringify(result, null, 2) + '\n'
);

for (const record of records) {
  console.log(
    `${record.component}: ` +
    `${record.historicalQualification} / ` +
    `${record.remediationDecision}`
  );
}

console.log(
  `Historical qualification records: ${records.length}`
);

console.log('Current vulnerability clearance: NOT ESTABLISHED');
console.log('Build execution authorized: NO');
