# RCA-007 to RCA-009 — Engineering Publication Assurance

- WBS: WBS-004.01
- Date: 2026-12-23
- PR: #66
- Hosted CI run: 51396000808
- Status: Corrective implementation complete; acceptance pending

## Impact

Three mandatory hosted CI controls failed, blocking PR
acceptance. No runtime failure or genuine credential
exposure was identified by this investigation.

## RCA-007 — Repository Integrity

- Cause: 437 trailing-whitespace violations across 19
  captured evidence files.
- Contributing factor: Local validation excluded raw
  evidence from the complete hosted whitespace check.
- Correction: Normalize publication copies while
  preserving original evidence and transformation hashes.
- Retest: Complete tracked diff integrity passed.
- Preventive action: Validate the complete publication
  diff before pushing.

## RCA-008 — Dependency Compatibility

- Cause: Reference service urllib3 2.8.1 conflicted with
  shared test dependency urllib3 2.8.0.
- Contributing factor: Packaged runtime tests did not
  reproduce combined hosted dependency installation.
- Correction: Align shared test lock to 2.8.1 using
  the existing version-specific hash block.
- Retest: Exact lock change verified; hosted installation
  and unit regression pending.
- Preventive action: Check overlapping dependency pins
  when modifying service dependency locks.

## RCA-009 — Secret Scanner False Positive

- Cause: Gitleaks generic-api-key detected two inherited
  public GPG fingerprint occurrences in Trivy metadata.
- Evidence: Exact metadata matches against the original
  assessed image and pinned upstream Python image.
- Correction: Sanitize the two verified occurrences in
  the publication copy without changing scan results.
- Retest: Sanitization and evidence integrity passed.
  Historical findings remain pending disposition.
- Preventive action: Run the existing pinned secret
  scanner before publishing engineering evidence.

## Evidence and Residual Risks

- Original evidence checksums: 69/69 verified.
- Revised evidence checksums: 70/70 verified.
- Transformation record:
  [publication-transformations.json](../evidence/WBS-004.01/publication-transformations.json)
- Original evidence retained privately outside Git.
- Historical findings require approved disposition.
- Hosted CI acceptance remains mandatory.
- No scanner exemptions or policy changes introduced.
- Reusable pre-publication tooling deferred to avoid
  expanding WBS-004.01 scope.

## Closure Criteria

- Approved Git history disposition completed.
- Mandatory hosted CI controls pass.
- Existing acceptance and governance records reconciled.
