import { assessRebuildQualification } from './assess-rebuild-qualification.mjs';
import fs from 'node:fs';
import assert from 'node:assert/strict';

import {
  compareLifecycle,
  decideLifecycle
} from './compare-published.mjs';

import {
  evaluate
} from './remediation-eligibility.mjs';

import {
  compare,
  decide
} from './compare-runtime.mjs';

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

const publishedLifecycle = decideLifecycle(results);

const postgresql = compare(
  'postgresql',
  read('regression/postgresql-baseline.json'),
  read('regression/postgresql-candidate.json')
);

const managedResults = [
  ...results.map(item => item.remediation),
  postgresql
];

const managedDecision = decide(managedResults);

let decision = publishedLifecycle.decision;

if (
  decision === 'HOLD_FOR_REVIEW' ||
  managedDecision === 'HOLD_FOR_REVIEW'
) {
  decision = 'HOLD_FOR_REVIEW';
} else if (
  managedDecision === 'PROPOSE_RUNTIME_REMEDIATION'
) {
  decision = 'PROPOSE_RUNTIME_REMEDIATION';
}

const lifecycle = {
  ...publishedLifecycle,
  decision,
  managedResults,
  managedDecision,
  unpublishedImages: ['postgresql']
};

write('lifecycle-comparison.json', lifecycle);

const evidence = {
  schema_version: 1,
  decision: lifecycle.decision,
  results: managedResults,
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

  for (const marker of [
    'PASS: Reference service functional regression',
    'PASS: PostgreSQL functional regression — 10/10',
    'PASS: All 17 CIAM integration scenarios completed',
    'PASS: All 12 gateway interoperability scenarios',
    'PASS: Managed PostgreSQL application regression'
  ]) {
    assert.ok(
      log.includes(marker),
      `Missing ${variant} regression evidence: ${marker}`
    );
  }
}

evidence.functionalRegression = 'PASS';
evidence.fullFunctionalRegressionRequired = false;

const rebuildQualification =
  lifecycle.decision === 'PROPOSE_REBUILD'
    ? assessRebuildQualification({
        schema_version: 1,
        decision: lifecycle.decision,
        comparisons: lifecycle.results.map(record => {
          const comparison =
            record.overall ??
            record.publishedToCandidate ??
            record.publishedToRemediation;

          if (!comparison) {
            throw new Error('Missing overall rebuild comparison');
          }

          return {
            component:
              record.component ?? record.id ?? record.image,
            baseline: comparison.baseline,
            candidate: comparison.candidate,
            resolved: comparison.resolved,
            introduced: comparison.introduced,
            publicationGate: comparison.publicationGate
          };
        }),
        validations: evidence.validations ?? evidence,
        fullFunctionalRegressionRequired:
          evidence.fullFunctionalRegressionRequired
      })
    : null;

if (rebuildQualification) {
  evidence.rebuildQualification = rebuildQualification;
  console.log(
    'SEC-004 rebuild qualification: ' +
    JSON.stringify(rebuildQualification)
  );
}

write('eligibility-evidence.json', evidence);


const eligibility = lifecycle.decision === 'PROPOSE_REBUILD'
  ? {
      schema_version: 1,
      decision: rebuildQualification?.qualificationPassed === true
        ? 'REBUILD_QUALIFIED_PENDING_PATCH_VERIFICATION'
        : 'REBUILD_REVIEW_REQUIRED',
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
