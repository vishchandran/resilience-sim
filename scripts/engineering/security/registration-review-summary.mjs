import fs from 'node:fs';

export function renderRegistrationReview({
  ownerReviewRequired = [],
  recoveryReview = []
} = {}) {
  if (
    !Array.isArray(ownerReviewRequired) ||
    !Array.isArray(recoveryReview)
  ) {
    throw new TypeError('Invalid owner review evidence');
  }

  const total =
    ownerReviewRequired.length + recoveryReview.length;

  return [
    '## SEC-004 — Governance registration review',
    '',
    `**Status:** ${
      total > 0 ? 'OWNER REVIEW REQUIRED' : 'CLEAR'
    }`,
    '',
    '| Review category | Count |',
    '|---|---:|',
    `| Unresolved governance targets | ${ownerReviewRequired.length} |`,
    `| Registration recovery reviews | ${recoveryReview.length} |`,
    '',
    total > 0
      ? 'Review retained registration execution and recovery evidence before authorizing deferred operations.'
      : 'No unresolved registration targets or recovery reviews.',
    '',
    'This report does not authorize publication, deployment, issue closure or governance approval.',
    ''
  ].join('\n');
}

export function appendRegistrationReview(
  review,
  summaryPath = process.env.GITHUB_STEP_SUMMARY
) {
  const report = renderRegistrationReview(review);

  if (summaryPath) {
    fs.appendFileSync(summaryPath, report + '\n', 'utf8');
  }

  return report;
}
