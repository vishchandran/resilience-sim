# Baseline V2 Publication Approval Package

> **Superseded current-status notice:** This document preserves the historical approval request and evidence. The current publication record is [Baseline V2 Final Publication Record](Baseline-V2-final-publication-record.md). PR #97 and PR #98 are merged; the approved controls remain GREEN, 596.5h remaining effort and CAD 326,312 funding. Historical pending-publication wording below must not be used as the current disposition.

**Branch:** `feat/baseline-v2`
**Published V1 source:** `14a0172724431eaac06a8d62fcbfd37faa100853`
**Automation checkpoint retained:** `eed9715d4f97f1d15bb31fe92042a495cfede05`
**Implementation status:** Ready for explicit final publication approval; not merged.
**Overall program health:** GREEN under DEC-039; open risks, issues, HOLDs and security restrictions remain in force.

## Delivered change

- Activated the approved 278-record WBS and 1,119-record traceability source artifacts.
- Preserved source actuals and calculation fields; detailed calculations use 244 non-roll-up WBS records / 685.5 hours and exclude 34 duplicated roll-up rows.
- Reconciled December 27 controls: 56.066667h WBS actual, 25.5h non-WBS actual, 81.566667h total actual, and 596.5h approved remaining effort.
- Updated INI-002, PLN-001, PLN-002, PLN-003 and PLN-004 with the V2 release, acceptance and control decisions.
- Generated the compact six-section GOV-001 executive dashboard.
- Archived superseded V1 dependencies, planned checks and stage gates with historical evidence and approvals.
- Added V2 dependency/check projections, release gates, financial projection reconciliation and explicit capacity/funding escalation.
- Kept formal requirement acceptance false until authorized release evidence exists.

## Release roadmap

| Release | Scope | Gate/date |
|---|---|---|
| R1 | GMT + Foundational Resilience | R1-G3 — 2027-02-26 |
| R2 | Wire + Distributed Resilience | R2-G3 — 2027-03-31 |
| R3 | Enterprise + Cyber Resilience | R3-G3 — 2027-04-29 |
| G4 | Program Closure | G4 — 2027-04-30 |

## Validation evidence

- Core governance validation: PASS, zero errors.
- Executive metric reconciliation: PASS.
- Dashboard/output validation and deterministic generation: PASS.
- Management-attention checks: PASS, with existing ISS-002 and ISS-003 overdue warnings retained.
- Consolidated integrated acceptance: PASS — `evidence/Baseline-V2-integrated-acceptance-2026-12-28.json`.
- The 95-test governance automation regression was not repeated.

## Decision required before publication

The registered funding baseline is CAD 233,000. The detailed V2 effort models CAD 274,932 at the existing blended rate, an indicative CAD 41,932 gap. Capacity and funding are not assumed. This exposure remains open and is not risk acceptance; the formally approved overall program health remains GREEN under DEC-039.

## Approval request

Program Owner approval is requested to publish and merge the Baseline V2 implementation on `feat/baseline-v2`. This approval does not constitute formal requirement acceptance and does not authorize future release gates; those remain subject to R1-G3, R2-G3, R3-G3 and G4 evidence and authorization.

## Baseline V2 — Approved modeled financial baseline

Program Owner approval: December 28, 2026 (DEC-V2-003).

| Financial control | Approved value |
|---|---:|
| Detailed delivery baseline | 685.5h |
| Remaining effort at approval | 596.5h |
| Historical actual effort | 81.566667h |
| Forecast effort at approval | 678.066667h |
| Historical V1 funding envelope | CAD 279,600.00 |
| V2 modeled baseline delivery cost | CAD 274,907.92 |
| Forecast base cost at approval | CAD 271,926.91 |
| Approved contingency reserve | CAD 54,385.38 |
| Approved V2 funding envelope | CAD 326,312.29 |
| Funding increase against V1 | CAD 46,712.29 |

The approved envelope uses the forecast base cost at approval
plus a 20% contingency reserve. The existing V1 blended
modeling rate is retained. Historical financial records remain
unchanged.

This is modeled simulation-program funding, not authorization
of actual cash expenditure. Release baseline dates remain
unchanged. Capacity recovery is monitored independently of
funding approval. No additional working hours are authorized.

## Final Program Owner publication disposition

**Approval date:** 2026-12-28

**Authority:** Program Owner

**Disposition:** Approved for controlled publication through PR #97,
subject to mandatory hosted CI and repository integrity controls.

The Program Owner confirmed publication authorization following
successful consolidated technical acceptance.

### Approved baseline

| Control | Approved position |
|---|---|
| Program health | GREEN |
| Baseline effort | 685.5 hours |
| Recorded actual effort | 81.566667 hours |
| Remaining effort | 596.5 hours |
| Forecast total effort | 678.066667 hours |
| Modeled funding envelope | CAD 326,312.29 |
| Contingency reserve | CAD 54,385.38 |
| R1 production target | 2027-02-26 |
| R2 production target | 2027-03-31 |
| R3 production target | 2027-04-29 |
| G4 program closure target | 2027-04-30 |

### Acceptance evidence

- Consolidated automated technical acceptance passed.
- Historical actual effort and approved source artifacts reconciled.
- Executive metrics independently reconciled.
- Management attention regression: 10/10 passed.
- Governance SVG validation: 20 assets passed.
- Deterministic generation and repository integrity passed.
- Historical artifact approval metadata retained in the archive.

### Accepted publication limitations

- Original V1 document content and historical illustrations remain
  retained under explicit V2 amendment precedence.
- Release architecture diagrams describe deployment scope rather
  than detailed component connectivity.
- Automated document checks do not constitute comprehensive
  semantic validation of every historical statement.
- Independent desktop and mobile visual inspection was not
  evidenced in the automated acceptance output.

### Continuing restrictions

LIFE-M1 remains on HOLD. Existing technical issues, security
restrictions, conditional sequencing authorizations and capacity
recovery actions remain unchanged.

No additional working hours, risk acceptance, security exceptions,
production authorization or governance automation changes are approved.

Publication approval is not G3 production authorization or G4
program closure.

Hosted CI and merge verification remain pending until independently
confirmed against the final implementation commit.
