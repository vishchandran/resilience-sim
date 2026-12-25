# RCA-016 — Secret Security CI False Positive and Git History Scope

## 1. Incident Information

| Attribute | Value |
|---|---|
| Incident ID | RCA-016 |
| Work package | WBS-007.01 |
| Category | Engineering / CI Security |
| Severity | Delivery disruption; no confirmed security exposure |
| Status | Resolved — pending governance acceptance |
| Detection | GitHub Actions Secret Security |
| Superseded PR | #80 |
| Corrective PR | #81 |
| Merge commit | ac848744428cc8108c8902192261be346dd1f1d8 |

## 2. Executive Summary

During WBS-007.01 publication, GitHub Actions repeatedly
failed the Gitleaks Secret Security check.

The scanner classified a SHA256 artifact checksum in
the banking API evidence manifest as a generic API key.

Investigation established that the checksum was not a
credential. The finding originated from historical content
in the superseded PR #80 branch.

The CI workflow used the Gitleaks --all history option.
Combined with a full Git checkout, this caused scanning
to include unrelated remote branch history.

The workflow was corrected to scan history reachable
from the current GitHub Actions commit.

PR #81 subsequently passed hosted Secret Security and
mandatory Engineering CI validation and was merged.

No confirmed credential exposure or production impact
was identified.

## 3. Symptoms and Evidence

Initial Gitleaks finding:

- Rule: generic-api-key
- File: docs/03-execution/evidence/WBS-007.01/evidence-manifest.json
- Original finding commit: 25dc92fb0c6d56d8c89b42815fd694f2a089eaa2
- Classification: SHA256 artifact checksum false positive.

The original finding was independently verified as an
artifact checksum rather than an API credential.

## 4. Investigation Findings

The investigation established:

1. The original finding was not reachable from the
   PR #81 candidate commit.
2. The original finding was not reachable from main.
3. The original finding was not reachable from the
   GitHub PR #81 merge reference.
4. Exactly one inspected remote reference contained
   the problematic commit:
   refs/remotes/origin/feat/wbs-00701-api-contracts
5. Gitleaks scanning all references returned one finding.
6. Gitleaks scanning PR #81 reachable history returned
   zero findings.

This established that unrelated remote branch history
was responsible for the hosted scanner discrepancy.

## 5. Root Cause

The Secret Security workflow configured Gitleaks with:

--log-opts="--all"

The workflow also retrieved complete Git history.

Consequently, Gitleaks scanned all available references,
including the superseded PR #80 branch.

The historical SHA256 checksum triggered the generic
API key detection rule.

The root cause was an incorrectly broad Git history
scanning scope, combined with a checksum false positive.

## 6. Contributing Factors

- Full-history checkout exposed unrelated branch history.
- Scanner scope was broader than the intended PR validation.
- Local validation did not initially reproduce the exact
  hosted reference inventory.
- The checksum representation triggered a generic
  secret-detection pattern.
- Diagnostic scripts encountered shell error-handling
  and report-generation issues during investigation.

Routine command/script errors are recorded here only
as contributing troubleshooting friction. They are
not separate incidents requiring individual RCAs.

## 7. Corrective Actions

| Action | Result |
|---|---|
| Verify checksum false positive | PASS |
| Identify stale PR #80 reference | PASS |
| Compare all-reference and PR-reachable scans | PASS |
| Restrict Gitleaks to GITHUB_SHA reachable history | PASS |
| Preserve Gitleaks security enforcement | PASS |
| Validate corrected local scan | PASS |
| Validate hosted Secret Security | PASS |
| Validate hosted Engineering CI | PASS |
| Merge corrected implementation | PASS |

Corrected scanner argument:

--log-opts="${GITHUB_SHA}"

Corrective commit:
e56c1dfd9b4db5e667fa259ee59eee1d1cefbcdf

Merged PR:
https://github.com/vishchandran/resilience-sim/pull/81

## 8. Regression and Closure Evidence

- All-reference diagnostic: one historical false positive.
- PR-reachable diagnostic: zero findings.
- Corrected local Gitleaks validation: PASS.
- Hosted Secret Security: PASS.
- Hosted Engineering CI: SUCCESS.
- Governance Command Centre CI: SUCCESS.
- PR #81 merged successfully.
- Merge commit: ac848744428cc8108c8902192261be346dd1f1d8.

## 9. Residual Risks

- Future branches may introduce genuine credentials or
  new false-positive patterns.
- Gitleaks must continue scanning the intended commit
  history and current working directory.
- Changes to scanner configuration must retain existing
  security enforcement and thresholds.

No security suppression or blanket exclusion was
introduced as part of this correction.

## 10. Lessons Learned

1. Define the intended Git history boundary explicitly.
2. Reproduce hosted scanner behaviour before changing CI.
3. Distinguish actual secrets from cryptographic evidence.
4. Preserve raw scanner reports and checksums.
5. Prefer one evidence-backed corrective action over
   repeated speculative workflow modifications.
6. Consolidate material incidents rather than producing
   separate RCAs for routine command failures.

## 11. Closure Assessment

Technical corrective action: COMPLETE
Local security validation: PASS
Hosted security validation: PASS
Engineering CI: SUCCESS
PR #81 merge: COMPLETE

Formal governance acceptance and RCA approval:
PENDING PROGRAM OWNER REVIEW.

No production deployment or governance publication
is authorized by this RCA draft.
