# RCA-011 — SEC-004 Registration Synchronization Failure

## 1. Incident summary

- Incident dates: December 22–23, 2026.
- Investigation date: December 23, 2026.
- Capability: SEC-004 Continuous Security Patch Remediation.
- Classification: Governance synchronization failure.
- Priority: Medium (proposed).
- Owner: DevSecOps, supported by Program Governance.
- Disposition: Parallel engineering maintenance.
- Status: Root cause confirmed; operational recovery pending.
- Corrective disposition approved: December 23, 2026.

## 2. Incident timeline

- December 21: Manual remediation execution succeeded.
- December 21: ISS-013 registration and closure approved.
- December 21: GitHub issue #46 closed before governance
  registration was published.
- December 22: Scheduled controlled remediation failed.
- December 23: Scheduled controlled remediation failed again.
- December 23: Historical evidence retrieved and six controlled
  replay scenarios passed.

## 3. Symptoms and impact

Controlled execution terminated with:

    AssertionError [ERR_ASSERTION]:
    Unresolved registration ambiguity requires review

The assertion occurred in execute-issue-registration.mjs,
line 101, at historical source commit:

    728aefd2c2e2dec7ed21a858550be285a8909b62

Assessment, evidence integrity and controlled execution
authorization passed. Both historical assessments reported
zero vulnerability findings.

Controlled remediation could not complete. No failure of
published-image vulnerability monitoring was established.

No direct blocker to independent WBS-004/005 delivery was
identified. WBS-004.02 runtime acceptance remains separately
blocked by ISS-018.

## 4. Evidence references

- December 21 successful manual run: 50859663036.
- December 22 failed scheduled run: 51086513918.
- December 23 failed scheduled run: 51358260781.
- December 23 controlled execution job: 158676517728.
- December 23 controlled evidence artifact: 17672334409.
- GitHub issue: #46 / ISS-013.
- Pending governance registration PR: #47.
- Controlled replay evidence:
  ../evidence/SEC-004/RCA-011/controlled-reproduction.txt

Historical authentication artifacts were retrieved and retained
privately. Raw authentication artifacts are not published.

## 5. Confirmed root cause

The published engineering issue register contained 12 records
and did not contain ISS-013.

GitHub issue #46 was closed, while its approved registration
remained unpublished.

The reconciliation function correctly classified this state as:

    REVIEW_CLOSED_UNREGISTERED_ISSUE

The controlled execution safeguard rejected the resulting
registration ambiguity before registration writes.

The underlying process failure was the sequencing of issue
closure ahead of publication of its governance registration.

The initial hypothesis of incomplete ISS-013 registration was
confirmed through historical replay.

No security remediation engine code defect was identified
for this incident.

## 6. Previous acceptance limitation

The successful December 21 manual execution preceded the
subsequent inconsistent registration state.

Existing unit tests already cover closed unregistered issues.
The observed failure therefore represents an operational
state inconsistency rather than an identified missing safeguard.

## 7. Credential security

Both failed scheduled execution logs explicitly reported:

    PASS: Installation token revoked

The generic controlled execution or credential revocation
failure message did not establish a credential revocation
failure.

No credential revocation failure was identified.

## 8. Controlled reproduction

Historical reconciliation code was executed against the
December 22 and December 23 retained issue snapshots.

Canonical issue URLs were reconstructed for replay because
the retained snapshots did not include html_url.

| Snapshot | Register | Ambiguities | Result |
|---|---|---:|---|
| Dec 22 | Historical | 1 | Failure reproduced |
| Dec 22 | Published | 1 | Failure reproduced |
| Dec 22 | Reconciled | 0 | PASS |
| Dec 23 | Historical | 1 | Failure reproduced |
| Dec 23 | Published | 1 | Failure reproduced |
| Dec 23 | Reconciled | 0 | PASS |

All six scenarios retained writeAuthorized=false.

Both reconciled scenarios classified issue #46 as already
registered.

No repository files, GitHub issues or security safeguards
were modified during reproduction.

## 9. Approved corrective and preventive actions

1. Publish the approved ISS-013 registration and closure
   through the planned governance reconciliation.
2. Supersede outdated registration PR #47.
3. Verify and reconcile the pending registration marker
   through the approved registration process.
4. Validate an on-demand SEC-004 execution against the
   newly published governance baseline.
5. Verify the subsequent scheduled execution.
6. Require governance registration publication before
   completing future automated security issue closures.

Engineering remediation may continue while governance
registration is pending.

No changes to registration ambiguity safeguards, security
release gates, authentication controls or publication
authorization are approved.

PostgreSQL publication restrictions remain unchanged.

## 10. Residual risk and closure criteria

Controlled remediation remains operationally unverified
until the reconciled governance baseline is published and
hosted execution succeeds.

Closure requires:

- Approved governance registration published.
- PR #47 reconciled.
- Registration marker disposition verified.
- On-demand controlled execution passed.
- Subsequent scheduled execution passed.
- Credential revocation verified during retest.
- Existing security safeguards retained.
- Evidence and governance records reconciled.

Historical replay is complete. Hosted operational recovery
and final closure remain pending.

No new engineering issue is proposed for this incident.
Maintenance effort is tracked separately from WBS delivery.
Program baseline dates remain unchanged.
