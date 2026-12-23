# RCA-006 — Vulnerability Scanner Cache Permissions

## 1. Incident overview

| Attribute | Detail |
|---|---|
| Activity | WBS-004.01 |
| Classification | Security assessment infrastructure defect |
| Proposed priority | High |
| Technical status | Workaround verified |
| Governance status | Permanent correction pending |

## 2. Problem statement

Local vulnerability assessments failed before producing
valid scan reports.

The scanner reported a permission failure while attempting
to create its default cache directory.

Scanner failure prevented security clearance.

## 3. Confirmed root cause

The online fallback path in the release gate executed
Trivy as a non-root user without an explicit writable cache.

The scanner environment resolved its default cache under
the root filesystem, where the executing user lacked
write permission.

The existing verified database workflow was not affected
by this specific fallback defect.

## 4. Immediate mitigation

Reuse the existing verified database preparation mechanism.

The assessment database was downloaded into an explicit
writable directory, verified for freshness and integrity,
and supplied through SECURITY_SCAN_DB.

Database integrity was checked before and after assessment.

## 5. Validation

The final reference-service and collector assessments
reported zero detected vulnerability findings.

Both policy evaluations passed using the verified database.

These are point-in-time assessment results and do not
establish absence of all vulnerabilities.

## 6. Permanent corrective action

Registered engineering issue:
[ISS-014](https://github.com/vishchandran/resilience-sim/issues/62).

Approved for parallel maintenance on December 23, 2026.

Correct the online fallback cache configuration and retain
non-root execution, database integrity verification and
existing security policy enforcement.

Add regression coverage for writable cache initialization.

Do not weaken scanner failure handling or publication gates.

## 7. Residual limitations

The online fallback implementation remains unchanged.

The verified database path is the validated workaround.

No automatic publication or deployment authorization
has been granted.

## 8. Evidence

- [Initial assessment failure](../evidence/WBS-004.01/04-security-assessment/security-assessment.txt)
- [Cache investigation](../evidence/WBS-004.01/04-security-assessment/scan-db-diagnostic.txt)
- [Verified assessment](../evidence/WBS-004.01/04-security-assessment/verified-security-assessment.txt)
