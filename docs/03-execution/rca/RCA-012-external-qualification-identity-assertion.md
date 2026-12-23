# RCA-012 — External Qualification Identity Assertion Failure

| Attribute | Value |
|---|---|
| Incident date | December 23, 2026 |
| Capability | SEC-004 |
| Related engineering issue | ISS-018 / GitHub #67 |
| Related delivery activity | WBS-004.02 |
| Status | Locally resolved; hosted acceptance pending |
| Security risk acceptance | None |

## 1. Problem statement

The new external candidate reassessment wrapper incorrectly classified
all four observability image assessments as infrastructure failures,
although vulnerability scanning and the existing image identity verifier
completed successfully.

## 2. Impact

The defect prevented reliable automated classification of external
qualification candidates.

All four images remained blocked by the existing security policy.
No candidate image was deployed or published, and no security control
was bypassed.

The underlying WBS-004.02 security blocker remains unresolved.

## 3. Investigation

The original assessment evidence was preserved and all 43 evidence
checksums were verified.

The investigation compared registry index, ARM64 manifest, configuration,
Docker image and scanner image identities for Prometheus, Loki, Tempo
and Grafana.

The existing identity verifier accepted all four images.

## 4. Confirmed root cause

The additional wrapper assertion required the Docker image ID to equal
the image configuration digest.

For the four observed images, Docker Desktop returned the registry index
digest as its image ID. Trivy returned the configuration digest.

The wrapper incorrectly treated these distinct but related identities
as interchangeable.

The exact Docker implementation mechanism responsible for this metadata
representation was not independently investigated. It was unnecessary
to establish the wrapper defect.

## 5. Corrective action

The wrapper now accepts Docker image IDs only when they match an identity
within the independently verified registry, ARM64 manifest or
configuration digest chain.

The scanner image ID must continue to match the configuration digest.

The existing identity verifier, release gate and approved runtime
inventory remain unchanged.

## 6. Preventive action

Permanent regression coverage validates supported identity
representations, unrelated digest rejection, platform validation,
scanner identity and security gate consistency.

Candidate-level discovery failure isolation was also implemented
as a separate enhancement to prevent one upstream discovery failure
from suppressing assessments of other candidates.

## 7. Retest results

| Validation | Result |
|---|---|
| Controlled identity replay | 40/40 passed |
| Existing identity unit tests | 12/12 passed |
| Persistent identity and assessment regression | 28/28 passed |
| Corrected live candidate assessments | 4/4 completed |
| Infrastructure errors after correction | 0 |
| Policy-blocked candidates | 4 |
| Original and corrected evidence checksums | 86/86 verified |
| Final targeted regression suite | 46/46 passed |
| Local workflow validation | Passed |

The four candidate images continue to contain 206 unresolved
vulnerability finding occurrences.

## 8. Residual risks and closure criteria

Hosted ARM64 execution of the external qualification job remains
pending.

Hosted execution must verify source identity, evidence integrity,
correct assessment classification and authorization boundaries.

The existing managed remediation lifecycle must remain independent.

RCA closure requires successful hosted acceptance and reconciliation
of the final evidence.

ISS-018 remains open until the required upstream images satisfy
security and runtime qualification criteria.

## 9. Evidence

- [Assessment comparison](../evidence/SEC-004/RCA-012/assessment-comparison.json)
- [Identity correction regression](../evidence/SEC-004/RCA-012/identity-correction-regression.txt)
- [Failure isolation regression](../evidence/SEC-004/RCA-012/failure-isolation-regression.txt)
- [Workflow integration](../evidence/SEC-004/RCA-012/workflow-integration.txt)
- [Evidence checksums](../evidence/SEC-004/RCA-012/checksums.sha256)

Original full scanner reports are retained in local assessment
evidence directories. They are not duplicated in this RCA package.

## 10. Governance disposition

SEC-004 external qualification is parallel engineering maintenance.

No WBS baseline, security policy, risk acceptance, deployment
authorization or issue closure is changed by this corrective action.
