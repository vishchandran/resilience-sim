# Enterprise Resilience Simulation Program
## GOV-001 — Governance Command Centre

**Version:** 0.2

**Reporting date:** 2026-12-11

**Status:** Governance foundation

> Generated from authoritative governance registers. Do not edit this dashboard manually.

## 1. Executive overview

![Program health](assets/program-health.svg)

![Program lifecycle](assets/lifecycle-roadmap.svg)

## 2. Delivery health

![Delivery progress](assets/delivery-progress.svg)

[Detailed WBS](registers/wbs.csv) · [Dependencies](registers/dependencies.csv)

## 3. Governance overview

![Governance overview](assets/governance-overview.svg)

![Risk profile](assets/risk-profile.svg)

### Top three risks requiring attention

| ID | Risk | Existing rating | Mitigation |
| --- | --- | --- | --- |
| AR-001 | Shared-host memory capacity may be insufficient | High | Incremental resource benchmarking and tuning |
| AR-002 | Zero-RPO durability may not be achievable with provisional replication design | High | Validate persistence, acknowledgement and failover policies |
| AR-003 | Architecture complexity may exceed available delivery effort | High | Dependency-driven delivery sequencing and early integration |

Formal risk assessments remain subject to PLN-001.

### Assumptions requiring validation

| ID | Assumption | Validation |
| --- | --- | --- |
| ASM-001 | 20 hours per week available for delivery | PLN-001 capacity planning |
| ASM-002 | Eight-week program lifecycle remains achievable | Bottom-up WBS estimation |
| ASM-003 | Local Docker resources can support the architecture | Incremental benchmarking |

### Decisions requiring attention

| ID | Decision | Status |
| --- | --- | --- |
| DEC-004 | Architecture approval | Approved with conditions |

### Overdue items

No overdue items with assigned due dates.

### Upcoming items — next seven days

No upcoming items with assigned due dates.

## 4. Artifact approvals

| Artifact | Version | Status |
| --- | --- | --- |
| [INI-001 — Program Charter](../../docs/01-initiation/INI-001-program-charter.md) | 1.0 | Approved |
| [INI-002 — Opportunity & Feasibility Assessment](../../docs/01-initiation/INI-002-opportunity-feasibility-assessment.md) | 1.0 | Approved |
| PLN-001 — Integrated Program Plan | Pending | Pending |
| [PLN-002 — Requirements Specification](../../docs/02-planning/PLN-002-requirements-specification.md) | 1.1 | Approved |
| [PLN-003 — Architecture & Design](../../docs/02-planning/PLN-003-architecture-and-design.md) | 0.2 | Conditionally approved |
| PLN-004 — Integrated Test Strategy | Pending | Pending |
| [PLN-005 — TPMO Exception Register](../../docs/02-planning/PLN-005-tpmo-exception-register.md) | 1.0 | Approved |
| [GOV-001 — Governance Command Centre](../../docs/00-program-governance/GOV-001-command-centre.md) | 0.2 | Automation validation pending |

## 5. G2 readiness

![G2 readiness](assets/g2-readiness.svg)

| ID | Criterion | Status |
| --- | --- | --- |
| G2-C01 | Requirements baseline and PA-001 alignment | Complete |
| G2-C02 | Consolidated architecture technical review | Pending |
| G2-C03 | Individual requirements traceability | Pending |
| G2-C04 | Resolve governance exception EXC-001 | Pending |
| G2-C05 | Architecture risks and dependencies integrated | Pending |
| G2-C06 | Architecture validation strategy integrated | Pending |
| G2-C07 | Integrated delivery and L2 investment baseline | Pending |
| G2-C08 | Integrated test strategy approval | Pending |

**Formal G2 authorization:** Pending

Completion of acceptance conditions does not automatically authorize engineering execution.

### Requirements traceability

Baseline pending — individual mapping and test coverage will be completed before G2.

### Governance exceptions

| ID | Exception | Status |
| --- | --- | --- |
| EXC-001 | Governance register deferred until Planning | Open |
| EXC-002 | Standalone periodic status reporting waived | Active |
| EXC-003 | Actual financial variance reporting waived | Active |
| EXC-004 | Formal steering committee meetings waived | Active |
| EXC-005 | Standalone stakeholder communication plan waived | Active |
| EXC-006 | Multi-level approval hierarchy simplified | Active |
| EXC-007 | Detailed resource utilization reporting simplified | Active |
| EXC-008 | Subsidiary management plans consolidated | Active |

## 6. Source registers

- [Wbs](registers/wbs.csv)
- [Risks](registers/risks.csv)
- [Assumptions](registers/assumptions.csv)
- [Issues](registers/issues.csv)
- [Dependencies](registers/dependencies.csv)
- [Decisions](registers/decisions.csv)
- [Changes](registers/changes.csv)
- [Artifacts](registers/artifacts.csv)
- [Traceability](registers/traceability.csv)
- [Stage Gates](registers/stage-gates.csv)
- [Exceptions](registers/exceptions.csv)

---
All financial projections and business scenarios are hypothetical. Engineering execution remains subject to formal authorization.
