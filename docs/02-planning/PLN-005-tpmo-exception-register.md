# PLN-005 — TPMO Exception Register

<!-- BASELINE-V2-PRECEDENCE -->
> **Baseline V2 applicability:** Existing approved exceptions retain their original boundaries. Release-specific G3 authorization, formal production exit and G4 closure apply. No new exception is granted by this amendment.


| Document control | Value |
|---|---|
| Program | Enterprise Resilience Simulation Program |
| Phase | 02 — Planning |
| Version | 1.0 |
| Date | 2026-12-10 |
| Approval authority | Program Owner |
| Status | Approved |
| Validity | Program lifecycle, subject to stage-gate review |

## 1. Purpose

Establish proportionate program governance for an independently
managed simulation program by reducing administrative overhead
without compromising engineering quality, financial integrity,
security, resilience or operational readiness.

## 2. Approved exception register

| ID | Governance requirement | Approved exception and rationale | Residual risk | Compensating control | Approval date | Status |
|---|---|---|---|---|---|---|
| EXC-001 | Governance register during Initiation | Defer GOV-001 until Planning to avoid premature administrative overhead | Delayed consolidated tracking | Complete GOV-001 before G2 | 2026-12-08 | Open — approved |
| EXC-002 | Periodic status reports | Remove standalone weekly reports for a single-owner program | Reduced reporting history | Program Control Centre and stage-gate records | 2026-12-10 | Active |
| EXC-003 | Actual financial reporting | Waive actual expenditure, ETC, EAC and variance reporting; retain hypothetical investment and benefit analysis | Limited actual cost visibility | L0/L2 estimates, benefits, ROI and payback in program baselines | 2026-12-10 | Active |
| EXC-004 | Steering committee meetings | Replace formal committees with Program Owner reviews | Reduced independent oversight | Documented decisions, risks and stage-gate approvals | 2026-12-10 | Active |
| EXC-005 | Stakeholder communication plan | Consolidate communication and ownership responsibilities into PLN-001 | Informal communication | Defined ownership, dependencies and escalation responsibilities | 2026-12-10 | Active |
| EXC-006 | Multi-level approval hierarchy | Single Program Owner approval authority | Limited segregation of approval duties | Explicit approvals, residual-risk acceptance and version history | 2026-12-10 | Active |
| EXC-007 | Detailed resource utilization reporting | Simplify resource reporting; no individual timesheets | Reduced effort granularity | Estimated and actual effort, capacity and schedule monitoring | 2026-12-10 | Active |
| EXC-008 | Separate subsidiary management plans | Consolidate management plans into PLN-001 and GOV-001 | Potential gaps in management coverage | Integrated baseline, living registers and stage-gate completeness checks | 2026-12-10 | Active |

All exceptions are approved by the Program Owner.
EXC-001 expires at G2 and must be resolved before authorization.
EXC-002 through EXC-008 remain valid through program closure,
subject to reassessment at each stage gate.

## 3. Non-waivable controls

The approved exceptions do not waive:

- Requirements, architecture and test traceability.
- Financial integrity and approved RPO requirements.
- Mandatory security and access controls.
- All eight mandatory resilience scenarios.
- Engineering quality, testing and acceptance evidence.
- Scope and baseline change control.
- Stage-gate authorization.
- Operational readiness, release transition, production validation, cleanup and formal exit.

## 4. Retained governance artifacts

| Artifact | Responsibility |
|---|---|
| Program Control Centre | Program oversight and lifecycle status |
| PLN-001 | Integrated delivery, schedule, capacity and investment baseline |
| PLN-002 | Approved requirements |
| PLN-003 | Architecture, design decisions and technical risks |
| PLN-004 | Integrated testing and acceptance |
| PLN-005 | Governance exceptions |
| GOV-001 | WBS, RAID, decisions, changes, traceability and stage gates |
| GitHub | Version control and artifact history |

New exceptions or changes to existing exceptions require
explicit Program Owner approval and documented compensating
controls. Administrative simplification must not be used
to waive technical acceptance criteria.

## 5. Revision history

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-10 | Initial approved register covering EXC-001 through EXC-008 |
