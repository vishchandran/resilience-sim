# RCA-010 — Observability backend image qualification failure

## 1. Incident overview

- Date: December 23, 2026
- WBS: WBS-004.02
- Engineering issue: [ISS-018](https://github.com/vishchandran/resilience-sim/issues/67)
- Priority: High
- Owner: DevSecOps
- Supporting team: Observability Engineering
- Status: Open — awaiting upstream remediation

## 2. Problem statement

All four intended observability backend images failed the
mandatory security publication gate. An alternative Loki
maintenance release also failed qualification.

## 3. Business and technical impact

Backend runtime acceptance is blocked. Independent
configuration engineering may continue. No production
exposure or customer impact has been demonstrated.

## 4. Confirmed technical cause

The assessed images contain vulnerable compiled Go
dependencies. Tempo and Grafana contain additional findings.

Grafana contains 43 OS package findings and 126 findings
across 14 bundled data-source plugin binaries. Required
Prometheus, Loki and Tempo plugins account for 29 findings.

The exact upstream build-process cause remains unverified.

## 5. Investigation and evidence

| Component | Version | Findings | Outcome |
|---|---|---:|---|
| Prometheus | 3.17.0 | 16 | Blocked |
| Loki | 3.7.11 | 8 | Blocked |
| Tempo | 3.1.2 | 13 | Blocked |
| Grafana | 13.4.1 | 169 | Blocked |
| Loki alternative | 3.6.24 | 6 | Blocked |

Database freshness and integrity checks passed.
Both assessment exercises used identical database content.

The Loki alternative reduced detected findings by 25 percent
but retained six unresolved Go standard library findings.

See [candidate assessment evidence](../evidence/WBS-004.02/security/candidate-assessment-summary.json).

## 6. Corrective actions

- Obtain patched stable upstream ARM64 images.
- Retain the intended Loki 3.7.x release family.
- Verify immutable registry and platform identity.
- Reassess candidates using the existing security gate.
- Validate backend compatibility and runtime behaviour.

## 7. Preventive actions

Verify SEC-004 coverage for unapproved external candidates.
Address any discovery automation gap through parallel
security maintenance.

Do not add rejected candidates to the approved runtime
inventory.

## 8. Retest results

Loki 3.6.24: POLICY_BLOCKED.

Patched-image qualification and backend runtime regression
remain pending.

## 9. Residual risk and approved disposition

Program owner approved parallel security maintenance on
December 23, 2026.

Independent configuration engineering may continue.
Backend acceptance remains blocked.

No security policy exception, custom third-party build,
risk acceptance or publication authorization was granted.

## 10. Closure criteria

All four backend images must pass security qualification,
identity verification and runtime acceptance. Approved images
must be registered for continuous monitoring.

Governance reconciliation and evidence-based issue closure
are required. Original baseline and acceptance criteria
remain unchanged.
