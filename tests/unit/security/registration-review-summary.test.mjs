import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

import {
  renderRegistrationReview,
  appendRegistrationReview
} from '../../../scripts/engineering/security/registration-review-summary.mjs';

test('Empty review reports clear status', () => {
  const report = renderRegistrationReview();

  assert.match(report, /\*\*Status:\*\* CLEAR/);
});

test('Unresolved finding requires owner review', () => {
  const report = renderRegistrationReview({
    ownerReviewRequired: [{}]
  });

  assert.match(report, /OWNER REVIEW REQUIRED/);
  assert.match(report, /Unresolved governance targets \| 1/);
});

test('Recovery review remains visible', () => {
  const report = renderRegistrationReview({
    recoveryReview: [{}, {}]
  });

  assert.match(report, /OWNER REVIEW REQUIRED/);
  assert.match(report, /Registration recovery reviews \| 2/);
});

test('Mixed review categories retain independent counts', () => {
  const report = renderRegistrationReview({
    ownerReviewRequired: [{}, {}],
    recoveryReview: [{}]
  });

  assert.match(report, /Unresolved governance targets \| 2/);
  assert.match(report, /Registration recovery reviews \| 1/);
});

test('Untrusted finding content is not rendered', () => {
  const report = renderRegistrationReview({
    ownerReviewRequired: [{
      package: '<script>untrusted</script>'
    }]
  });

  assert.doesNotMatch(report, /<script>/);
});

test('Invalid review evidence is rejected', () => {
  assert.throws(() => renderRegistrationReview({
    ownerReviewRequired: null
  }));
});

test('Report explicitly preserves authorization restrictions', () => {
  const report = renderRegistrationReview();

  assert.match(report, /does not authorize publication/);
  assert.match(report, /deployment, issue closure/);
});

test('Summary appends without overwriting existing evidence', () => {
  const directory = fs.mkdtempSync(
    path.join(os.tmpdir(), 'sec004-review-')
  );

  try {
    const file = path.join(directory, 'summary.md');

    fs.writeFileSync(file, 'Existing evidence\n');

    appendRegistrationReview({
      ownerReviewRequired: [{}]
    }, file);

    const report = fs.readFileSync(file, 'utf8');

    assert.match(report, /^Existing evidence/);
    assert.match(report, /OWNER REVIEW REQUIRED/);
  } finally {
    fs.rmSync(directory, {
      recursive: true,
      force: true
    });
  }
});

test('Local execution without summary path remains supported', () => {
  const report = appendRegistrationReview({}, '');

  assert.match(report, /CLEAR/);
});
