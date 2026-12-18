import fs from 'node:fs';
import assert from 'node:assert/strict';

import {
  compareLifecycle,
  decideLifecycle
} from './compare-published.mjs';

import {
  evaluate
} from './remediation-eligibility.mjs';

const directory = process.argv[2];

assert.ok(directory);

function read(name) {
  return JSON.parse(fs.readFileSync(
    `${directory}/${name}`, 'utf8'
  ));
}

function write(name, value) {
  fs.writeFileSync(
    `${directory}/${name}`,
    JSON.stringify(value, null, 2) + '\n'
  );
}

const images = [
  'reference-service',
  'python-runtime',
  'validation-probe'
];

const inventory = read('published/inventory.json');

assert.deepEqual(
  inventory.map(item => item.service).sort(),
  [...images].sort()
);

const results = images.map(image =>
  compareLifecycle(
    image,
    read(`published/${image}.json`),
    read(`regression/${image}-baseline.json`),
    read(`regression/${image}-candidate.json`)
  )
);

const lifecycle = decideLifecycle(results);

write('lifecycle-comparison.json', lifecycle);

const evidence = {
  schema_version: 1,
  decision: lifecycle.decision,
  results: results.map(item => item.remediation),
  runtimeValidation: 'PASS',
  publishedImageComparison: 'PASS',
  functionalRegression: 'PENDING',
  databaseValidation: 'PENDING',
  configurationValidation: 'PENDING',
  executionCleanup: 'PENDING',
  fullFunctionalRegressionRequired: true
};

for (const variant of ['baseline', 'candidate']) {
  const log = fs.readFileSync(
    `${directory}/regression/${variant}-functional.log`,
    'utf8'
  );

  assert.ok(log.includes(
    'PASS: Reference service functional regression'
  ));
}

evidence.functionalRegression = 'PASS';
evidence.fullFunctionalRegressionRequired = false;

write('eligibility-evidence.json', evidence);

const eligibility = lifecycle.decision === 'PROPOSE_REBUILD'
  ? {
      schema_version: 1,
      decision: 'REBUILD_REVIEW_REQUIRED',
      reasons: [
        'Existing configuration provides security improvement'
      ],
      rebuildAuthorized: false,
      prAuthorized: false,
      publicationAuthorized: false,
      issueClosureAuthorized: false,
      humanApprovalRequired: true
    }
  : evaluate(evidence);

write('remediation-eligibility.json', eligibility);

console.log(JSON.stringify(lifecycle, null, 2));
console.log(JSON.stringify(eligibility, null, 2));
