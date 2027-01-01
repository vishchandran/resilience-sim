import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';

import {
  reconcileRebuildQualification
} from './reconcile-rebuild-qualification.mjs';

assert.equal(process.argv.length, 3);

const directory = process.argv[2];

function read(filename) {
  return JSON.parse(fs.readFileSync(
    path.join(directory, filename),
    'utf8'
  ));
}

function write(filename, value) {
  const destination = path.join(directory, filename);
  const temporary = `${destination}.reconcile-tmp`;

  fs.writeFileSync(
    temporary,
    JSON.stringify(value, null, 2) + '\n',
    { flag: 'wx' }
  );

  fs.renameSync(temporary, destination);
}

const lifecycle = read('lifecycle-comparison.json');
const evidence = read('eligibility-evidence.json');
const eligibility = read('remediation-eligibility.json');

assert.equal(evidence.executionCleanup, 'PASS');

const result = reconcileRebuildQualification(
  lifecycle,
  evidence,
  eligibility
);

if (result.changed) {
  write('eligibility-evidence.json', result.evidence);
  write('remediation-eligibility.json', result.eligibility);
}

console.log(JSON.stringify({
  changed: result.changed,
  decision: result.eligibility.decision,
  prAuthorized: result.eligibility.prAuthorized
}, null, 2));
