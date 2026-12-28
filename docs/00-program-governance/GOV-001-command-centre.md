# Enterprise Resilience Simulation Program
## GOV-001 — Executive Command Centre V2
**Reporting snapshot:** 2026-12-27
**Generated view — do not edit manually.**

## 01 — Executive Summary
![Executive summary](assets/exec-summary.svg)
![Overall program timeline](assets/exec-timeline.svg)
**Current phase:** 03 — Execution
**Next gate:** G3 — Execution closure

**LIFE-M1 — Foundation ready: HOLD.** foundation acceptance remains outstanding. Conditional sequencing authorization for independent WBS-006 activities only; DEC-025 / EXC-010.; Dec 27: authoritative blocked status aligned with existing HOLD disposition; foundation acceptance outstanding; ISS-016, ISS-017 and ISS-018 remain open; baseline and forecast dates unchanged

## 02 — Delivery & Schedule Performance
![Integrated effort](assets/exec-effort.svg)
![Delivery performance](assets/exec-delivery.svg)
![Workstream completion](assets/exec-workstreams.svg)

### Key milestones
| Milestone / gate | Baseline | Forecast | Actual | Status |
| --- | --- | --- | --- | --- |
| G1 — Initiation authorization | 2026-12-08 | 2026-12-08 | 2026-12-08 | Complete |
| Requirements and architecture approved | 2026-12-14 | 2026-12-14 | 2026-12-14 | Complete |
| Integrated plan and traceability review | 2026-12-14 | 2026-12-14 | 2026-12-14 | Complete |
| Governance exception closure and G2 readiness | 2026-12-14 | 2026-12-14 | 2026-12-14 | Complete |
| G2 — Planning baseline approval | 2026-12-14 | 2026-12-14 | 2026-12-14 | Complete |
| Foundation ready | 2026-12-22 | 2026-12-22 | — | HOLD |
| Banking platform ready | 2027-01-14 | 2027-01-14 | — | Planned |
| Observability ready | 2027-01-27 | 2027-01-27 | — | Planned |
| Resilience and cybersecurity ready | 2027-02-24 | 2027-02-24 | — | Planned |
| Integrated acceptance | 2027-03-15 | 2027-03-15 | — | Planned |
| G3 — Pre-Production authorization | 2027-03-15 | 2027-03-15 | — | Planned |
| Production authorization | 2027-03-17 | 2027-03-17 | — | Planned |
| Warranty authorization | 2027-03-19 | 2027-03-19 | — | Planned |
| Production and Warranty complete | 2027-04-06 | 2027-04-06 | — | Planned |
| G6 — Program closure approval | 2027-04-06 | 2027-04-06 | — | Planned |

[Detailed Gantt](assets/work-package-schedule.svg) · [WBS tracker](wbs-execution.csv)

## 03 — Financial Performance
![Budget and forecast](assets/exec-budget.svg)
![Earned value](assets/exec-earned-value.svg)
![Financial indices](assets/exec-financial-index.svg)
![Cumulative cost trend](assets/exec-cost-trend.svg)
**Financial health:** GREEN - within base budget

## 04 — Management Attention
### Active execution controls

| Reference | Control | Approved disposition |
| --- | --- | --- |
| LIFE-M1 | Foundation ready | HOLD — foundation acceptance remains outstanding. Conditional sequencing authorization for independent WBS-006 activities only; DEC-025 / EXC-010.; Dec 27: authoritative blocked status aligned with existing HOLD disposition; foundation acceptance outstanding; ISS-016, ISS-017 and ISS-018 remain open; baseline and forecast dates unchanged |
| DEC-034 | Independent WBS-008 component execution | Conditional GO for independently eligible WBS-008 activities following activity-specific dependency, architecture, security and acceptance review. WBS-008.01 direct predecessor WBS-007.05 satisfied. AML precedes fraud. |
| DEC-035 | Observability residual investigation deferral | Retain ISS-016, ISS-017 and ISS-018 open. Defer further ISS-016 and ISS-017 investigation until observability foundation recovery resumes. Record additional 2h against WBS-004.03 without completion credit or reduction in remaining effort. |
| DEC-036 | RCA-018 independent gateway investigation | Retain RCA-018 open and resume independent investigation from Step 9D.4. Recognize 4h separate investigation effort. PR 87 remains on HOLD pending RCA evidence and updated candidate qualification. |
| DEC-037 | SEC-004 controlled remediation acceptance | Accept merged replacement PR 94 remediation scope. Recognize 1h additional SEC-004 effort. Routine maintenance remains parallel under DEC-021. |

### Management checkpoints

| Date | Management action | Reference | Timing |
| --- | --- | --- | --- |
| 2027-01-04 | upstream patch availability and recovery forecast | DEC-038 / DEP-0080 | Upcoming |
| 2027-01-08 | foundation recovery readiness | DEC-038 / DEP-0080 | Upcoming |
| 2027-01-11 | contingency and resequencing decision | DEC-038 / DEP-0080 | Upcoming |

Management checkpoints are review dates, not revised baseline commitments or confirmed technical float.

### Outstanding technical dependency exposure

| Required date | Dependency | Sequence | Successor activity | Qualification |
| --- | --- | --- | --- | --- |
| 2027-01-14 | DEP-0080 | WBS-004.03 → WBS-014.01 | Instrument payment spans and correlation IDs | DEP-0080 requires WBS-004.03 completion before WBS-014.01. Accelerated delivery may bring dependency exposure forward. Calendar interval is not usable schedule float. LIFE-M1 remains on HOLD. |

[Approved decisions](registers/decisions.csv) · [Dependencies](registers/dependencies.csv) · [Engineering issues](engineering-issues-register.md)

### Priority risks
| ID | Risk | Owner | Mitigation | Due |
| --- | --- | --- | --- | --- |
| AR-001 | Shared-host memory capacity may be insufficient | Platform | Incremental resource benchmarking and tuning | Not assigned |
| AR-002 | Zero-RPO durability may not be achievable with provisional replication design | Database | Validate persistence, acknowledgement and failover policies | Not assigned |
| AR-017 | CI/CD identity compromise | DevOps / Security | Monitor available alerts; independently verify releases and emergency suspension | Not assigned |

### Priority issues
**Engineering issues:** 12 open; 5 Critical/High. [Engineering issues register](engineering-issues-register.md).

| ID | Issue | Owner | Resolution / action | Due |
| --- | --- | --- | --- | --- |
| ISS-002 | Python runtime and build dependency vulnerabilities | WS02 | Corrected immutable images published; mandatory CI controls implemented. Runtime regression passed. EXC-009 and residual preventive actions remain under review. | 2026-12-15 |
| ISS-003 | Docker network address pool exhaustion | WS02 | Explicit IPAM validated across 92 allocations. Deployment preflight and negative tests passed. Adaptive validation 93/93. RCA closure review pending. | 2026-12-15 |

### Pending decisions
No pending decisions recorded.

[Exceptions](registers/exceptions.csv) · [All governance registers](registers/)

## 05 — Upcoming Delivery Commitments
![Seven-day outlook](assets/exec-outlook.svg)
| ID | Activity | Forecast finish | Remaining h |
| --- | --- | --- | --- |
| WBS-008.01 | Implement mandatory AML and enhanced screening | 2026-12-29 | 4 |
| WBS-008.02 | Implement shared fraud profile and stale handling | 2026-12-30 | 4 |
| WBS-008.03 | Implement FX quotes expiry and reconfirmation | 2026-12-30 | 4 |
| WBS-008.04 | Test screening bypass rules and cross-product flags | 2026-12-31 | 3 |
| WBS-009.01 | Implement client idempotency and payload conflict checks | 2026-12-31 | 3 |
| WBS-009.02 | Implement transactional outbox and durable submission intent | 2027-01-01 | 4 |
| WBS-009.03 | Implement inbox deduplication and consumer acknowledgement | 2027-01-01 | 4 |
| WBS-009.04 | Test crash replay and duplicate prevention | 2027-01-01 | 3 |

### Blocked or overdue
| ID | Activity | Forecast finish | Status |
| --- | --- | --- | --- |
| WBS-004.02 | Configure Prometheus Loki Tempo and Grafana | 2026-12-21 | Blocked |
| WBS-004.03 | Verify telemetry correlation and resource limits | 2026-12-21 | Blocked |
| LIFE-M1 | Foundation ready | 2026-12-22 | HOLD |

## 06 — Lifecycle & Governance Assurance
![Governance assurance](assets/exec-assurance.svg)
| Gate | Target | Actual | Status |
| --- | --- | --- | --- |
| G1 — Initiation authorization | 2026-12-08 | 2026-12-08 | Complete |
| G2 — Planning baseline approval | 2026-12-14 | 2026-12-14 | Complete |
| G3 — Pre-Production authorization | 2027-03-15 | — | Planned |
| Production authorization | 2027-03-17 | — | Planned |
| Warranty authorization | 2027-03-19 | — | Planned |
| G6 — Program closure approval | 2027-04-06 | — | Planned |
**Formal G2 authorization:** Approved

[Artifact register](registers/artifacts.csv) · [Traceability register](registers/traceability.csv)

[CI/CD evidence](https://github.com/vishchandran/resilience-sim/actions)

---
All financial figures are hypothetical. Reporting is based on the approved snapshot date, not real-time monitoring.


## Detailed Program Management

Expand the relevant section for supporting governance information. Executive metrics are presented above.

<details>
<summary>Delivery and schedule detail</summary>

### Daily tasks

| Date | Task | WBS | Status |
| --- | --- | --- | --- |
| 2026-12-27 | Customer journey engineering acceptance; actual account journey and controlled payment journeys; integrated financial acceptance outstanding. | WBS-007.05 | Complete |
| 2026-12-27 | Additional telemetry and resource investigation effort recognized at Dec 27 cutoff; ISS-016 and ISS-017 residual investigation deferred under DEC-035. This investigation effort entry is complete; parent activity remains blocked and existing ETC is retained. | WBS-004.03 | Complete |
| 2026-12-27 | Independent RCA-018 gateway OOM and integrated capacity investigation; four additional hours recognized at Dec 27 cutoff under DEC-036. Effort entry complete; investigation remains open. | Pending | Complete |
| 2026-12-27 | Additional SEC-004 controlled dependency remediation and qualification effort recognized at Dec 27 cutoff under DEC-037. PR 94 merged; PR 87 remains on HOLD. | Pending | Complete |
| 2026-12-26 | Customer login and account UI engineering acceptance. | WBS-007.03 | Complete |
| 2026-12-26 | GMT and Wire submission and status UI engineering acceptance. | WBS-007.04 | Complete |
| 2026-12-25 | Balance and transaction history API engineering acceptance. | WBS-007.02 | Complete |
| 2026-12-24 | Shared clearing component acceptance; cumulative Dec 23-24 effort recognized at Dec 24 cutoff; daily allocation unconfirmed. | WBS-006.05 | Complete |
| 2026-12-24 | Banking API contract component acceptance completed Dec 24. | WBS-007.01 | Complete |
| 2026-12-23 | OpenTelemetry runtime assurance and acceptance | WBS-004.01 | Complete |

### Recently completed activities

| ID | Activity | Forecast finish | Remaining h | Status |
| --- | --- | --- | --- | --- |
| WBS-004.01 | Configure OTel SDK and collector | 2026-12-18 | 0 | Complete |
| WBS-005 | ARM64 and resource feasibility benchmarks | 2026-12-22 | Pending | Complete |
| WBS-005.01 | Measure idle and peak container memory | 2026-12-22 | 0 | Complete |
| WBS-005.02 | Benchmark ARM64 CPU and storage | 2026-12-22 | 0 | Complete |
| WBS-005.03 | Tune resource limits and document feasibility | 2026-12-22 | 0 | Complete |
| WBS-006 | Service schemas and ledger reservation atomicity | 2026-12-25 | Pending | Complete |
| WBS-006.01 | Define service-owned schemas and migrations | 2026-12-23 | 0 | Complete |
| WBS-006.02 | Implement ledger accounts and balanced postings | 2026-12-23 | 0 | Complete |
| WBS-006.03 | Implement atomic reservation and release | 2026-12-24 | 0 | Complete |
| WBS-006.04 | Implement atomic debit clearing credit and reservation consumption | 2026-12-24 | 0 | Complete |
| WBS-006.05 | Test concurrent reservations and accounting invariants | 2026-12-25 | 0 | Complete |
| WBS-007 | Customer journeys and API contracts | 2026-12-29 | Pending | Complete |
| WBS-007.01 | Define banking API contracts and errors | 2026-12-25 | 0 | Complete |
| WBS-007.02 | Implement balance and history APIs | 2026-12-25 | 0 | Complete |
| WBS-007.03 | Build customer login and account UI | 2026-12-28 | 0 | Complete |
| WBS-007.04 | Build GMT and Wire submission and status UI | 2026-12-28 | 0 | Complete |
| WBS-007.05 | Validate customer journeys | 2026-12-29 | 0 | Complete |

### Technical sequencing sensitivity

| ID | Activity | Technical float h |
| --- | --- | --- |
| WBS-004.02 | Configure Prometheus Loki Tempo and Grafana | 3.0 |
| WBS-004.03 | Verify telemetry correlation and resource limits | 3.0 |
| WBS-008.01 | Implement mandatory AML and enhanced screening | 0.0 |
| WBS-008.02 | Implement shared fraud profile and stale handling | 0.0 |
| WBS-008.03 | Implement FX quotes expiry and reconfirmation | 0.0 |
| WBS-008.04 | Test screening bypass rules and cross-product flags | 0.0 |
| WBS-010.01 | Implement GMT validation and screening orchestration | 0.0 |
| WBS-010.02 | Integrate FX reservation and ledger commitment | 0.0 |
| WBS-010.03 | Implement GMT network adapter and durable acceptance | 0.0 |
| WBS-010.04 | Implement pending unknown and confirmed failure handling | 0.0 |
| WBS-010.05 | Test GMT normal degraded and compensation paths | 0.0 |
| WBS-011.01 | Implement Wire validation screening and reservation | 0.0 |
| WBS-011.02 | Implement durable bank acknowledgement and async submission | 0.0 |
| WBS-011.03 | Implement synthetic SWIFT windows and network adapter | 0.0 |
| WBS-011.04 | Implement settlement accounting and confirmed failure handling | 0.0 |

Warranty: daily checks are planned in [daily capacity](registers/daily-capacity.csv). Forecast dates remain manually controlled; no automatic resource optimization is claimed.

Cost curve uses proportional planned human effort allocation of the existing base budget; it is not a vendor payment forecast. Modeled consumption is derived automatically from recorded actual hours using the blended base-budget allocation rate. It does not represent actual expenditure.

[Work package Gantt chart](assets/work-package-schedule.svg) · [Detailed activity schedule](registers/wbs.csv)

Criticality and usable resource float remain pending validation; no inferred critical path is shown.

</details>

<details>
<summary>Financial and effort detail</summary>

### Effort-buffer calculations

**Completed WBS activity savings (WBS-only):** 6.85 hours.

**Projected open activity overrun:** 0 hours.

**Projected WBS-only available buffer:** 6.85 hours.

**Projected unabsorbed overrun:** 0 hours.

**Unabsorbed WBS-only effort overrun:** 0 hours.

</details>

<details>
<summary>RAID and management actions</summary>

### Assumptions requiring validation

| ID | Assumption | Validation |
| --- | --- | --- |
| ASM-001 | 40 hours per week baseline capacity | PLN-001 capacity planning |
| ASM-002 | Indicative schedule through 2027-04-13; minimum fourteen-day Warranty | Bottom-up WBS estimation |
| ASM-003 | Local Docker resources can support the architecture | Incremental benchmarking |

### Decisions requiring attention

No outstanding decision requests recorded.

### Governance items due or overdue

| ID | Item | Due | Owner |
| --- | --- | --- | --- |
| ISS-002 | Python runtime and build dependency vulnerabilities | 2026-12-15 | WS02 |
| ISS-003 | Docker network address pool exhaustion | 2026-12-15 | WS02 |

No upcoming items with assigned due dates.

</details>

<details>
<summary>Governance and lifecycle assurance</summary>

### Artifact approvals

| Artifact | Version | Status |
| --- | --- | --- |
| [INI-001 — Program Charter](../../docs/01-initiation/INI-001-program-charter.md) | 1.0 | Approved |
| [INI-002 — Opportunity & Feasibility Assessment](../../docs/01-initiation/INI-002-opportunity-feasibility-assessment.md) | 1.0 | Approved |
| [PLN-001 — Integrated Program Plan](../../docs/02-planning/PLN-001-integrated-program-plan.md) | 1.0 | Approved |
| [PLN-002 — Requirements Specification](../../docs/02-planning/PLN-002-requirements-specification.md) | 1.3 | Approved |
| [PLN-003 — Architecture & Design](../../docs/02-planning/PLN-003-architecture-and-design.md) | 1.1 | Approved |
| [PLN-004 — Integrated Test Strategy](../../docs/02-planning/PLN-004-integrated-test-strategy.md) | 1.2 | Approved |
| [PLN-005 — TPMO Exception Register](../../docs/02-planning/PLN-005-tpmo-exception-register.md) | 1.0 | Approved |
| [GOV-001 — Governance Command Centre](../../docs/00-program-governance/GOV-001-command-centre.md) | 2.0 | Approved |

### G2 acceptance criteria

| ID | Criterion | Status |
| --- | --- | --- |
| G2-C01 | Requirements baseline and PA-001 alignment | Complete |
| G2-C02 | Consolidated architecture technical review | Complete |
| G2-C03 | Individual requirements traceability | Complete |
| G2-C04 | Resolve governance exception EXC-001 | Complete |
| G2-C05 | Architecture risks and dependencies integrated | Complete |
| G2-C06 | Architecture validation strategy integrated | Complete |
| G2-C07 | Integrated delivery and L2 investment baseline | Complete |
| G2-C08 | Integrated test strategy approval | Complete |


Completion of acceptance conditions does not automatically authorize engineering execution.

### Requirements traceability

Baseline established; detailed coverage verification required.

### Governance exceptions

| ID | Exception | Status |
| --- | --- | --- |
| EXC-001 | Governance register deferred until Planning | Closed |
| EXC-002 | Standalone periodic status reporting waived | Active |
| EXC-003 | Actual financial variance reporting waived | Active |
| EXC-004 | Formal steering committee meetings waived | Active |
| EXC-005 | Standalone stakeholder communication plan waived | Active |
| EXC-006 | Multi-level approval hierarchy simplified | Active |
| EXC-007 | Detailed resource utilization reporting simplified | Active |
| EXC-008 | Subsidiary management plans consolidated | Active |
| EXC-009 | Temporary build-time pip and vendored setuptools vulnerability exposure | Active |
| EXC-010 | Conditional sequencing of independent WBS-006 activities before LIFE-M1 acceptance | Active |

</details>

<details>
<summary>Reporting methodology and source registers</summary>

Trace mappings are planned candidates, not validated evidence. Cost entries are hypothetical, not actual expenditure.

Resource-constrained float is not established; technical-only float requires resequencing to use. Warranty includes a minimum 14 calendar days.

Critical path and resource-constrained float: pending validation.

Warranty: daily checks are planned in [daily capacity](registers/daily-capacity.csv). Forecast dates remain manually controlled; no automatic resource optimization is claimed.

Cost curve uses proportional planned human effort allocation of the existing base budget; it is not a vendor payment forecast. Modeled consumption is derived automatically from recorded actual hours using the blended base-budget allocation rate. It does not represent actual expenditure.

Criticality and usable resource float remain pending validation; no inferred critical path is shown.

### Source registers

- [Artifacts](registers/artifacts.csv)
- [Assumptions](registers/assumptions.csv)
- [Changes](registers/changes.csv)
- [Decisions](registers/decisions.csv)
- [Dependencies](registers/dependencies.csv)
- [Wbs](registers/wbs.csv)
- [Exceptions](registers/exceptions.csv)
- [Issues](registers/issues.csv)
- [Risks](registers/risks.csv)
- [Stage Gates](registers/stage-gates.csv)
- [Traceability](registers/traceability.csv)
- [contingency](registers/contingency.csv)
- [cost-tracker](registers/cost-tracker.csv)
- [daily-capacity](registers/daily-capacity.csv)
- [daily-tasks](registers/daily-tasks.csv)
- [financial-baseline](registers/financial-baseline.csv)
- [machine-workload](registers/machine-workload.csv)
- [planned-checks](registers/planned-checks.csv)

</details>
