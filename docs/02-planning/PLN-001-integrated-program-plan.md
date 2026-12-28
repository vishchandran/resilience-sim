# Enterprise Resilience Simulation Program

<!-- BASELINE-V2-PRECEDENCE -->
> **Baseline V2 — Active delivery baseline.** See [Baseline V2 — Active integrated delivery controls](#baseline-v2--active-integrated-delivery-controls). The approved V2 amendment takes precedence over superseded V1 dates, financial estimates, single-release sequencing and standalone Warranty or G5/G6 provisions. Original mandatory requirements, technical controls and historical approval records remain retained. Integrated publication acceptance is pending.

## PLN-001 — Integrated Program Plan

**Version:** 1.0 · **Date:** 2026-12-14 · **Status:** Approved

### 1. Executive program overview

Demonstrate proactive detection, safe recovery and measurable business continuity for simulated banking payments. Financial integrity and business recovery are assessed independently of technical recovery. The local simulation uses synthetic transactions and controlled failures; all enterprise financial figures are hypothetical.

| Delivery scope | Planning target |
|---|---:|
| Workstreams / increments / deliverables | 11 / 6 / 161 detailed activities |
| Approved delivery dates after G2* | 2026-12-14 to 2027-04-06 |
| Mandatory Warranty | 14 calendar days |
| Base effort / contingency | 581h / 0h |

* G2 — Planning Baseline Review.

Scope includes customer banking, GMT* and Wire payments, observability, recovery orchestration, independent recovery assurance, Command Centre and 19 resilience scenarios (8 operational, 11 cybersecurity), with 57 formal executions. Simulation execution capabilities are removed before Warranty. Physical disaster recovery and real payment network integration are outside scope.

* GMT — Global Money Transfer.

[Requirements](PLN-002-requirements-specification.md) · [Architecture](PLN-003-architecture-and-design.md)

**Program success scorecard — targets, not achieved results**

| Outcome | Acceptance target |
|---|---|
| Payment continuity | 99.95% availability for GMT and Wire |
| Proactive detection | Critical detectable failures visible within 6 seconds |
| Financial integrity | Zero lost acknowledged financial records, duplicate postings or unexplained discrepancies |
| Recovery assurance | All 19 scenarios meet applicable recovery and integrity criteria |
| Delivery assurance | 100% mandatory requirements traced to tests and evidence |
| Annual gross financial benefit | $163,500 hypothetical |

### 2. Delivery organization and accountability

| Workstream | Accountable engineering function |
|---|---|
| Infrastructure & environments | Infrastructure Engineering |
| Delivery pipeline & configuration | DevOps Engineering |
| Banking applications & payments | Application Engineering |
| Database & data platform | Database Platform Engineering |
| Security & identity | Information Security & Identity Engineering |
| Observability & alerting | Observability Engineering |
| Resilience & recovery | Resilience Engineering |
| Enterprise Resilience Command Centre | Command Centre Engineering |
| Simulation & workload | Simulation Engineering |
| Integrated testing & quality | Quality Engineering |
| Production & operational readiness | Site Reliability Engineering & Production Support |

Solution Architecture governs design and integration; Business Analysis validates business outcomes; Technical Program Management integrates delivery, dependencies, finances and governance. The Program Owner authorizes gates and material baseline changes. Teams are modeled enterprise functions sharing one actual human delivery resource supported by artificial intelligence.

### 3. Integrated delivery roadmap

[Integrated lifecycle schedule](../00-program-governance/assets/integrated-schedule.svg)

Milestones M1–M6* correspond to increment acceptance. Independent activities may overlap; mandatory handoffs and milestone acceptance remain ordered. G1* is closed; G2 authorizes Execution; G3 authorizes Pre-Production; G4 authorizes Production; G5 authorizes Warranty; G6 closes the program after operational handover.

* M1–M6 — Delivery milestones; G1–G6 — Lifecycle stage gates.

| Milestone | Exit condition |
|---|---|
| M1 | Reproducible foundation, security, telemetry and capacity benchmark |
| M2 | Integrated banking journeys, durable payment processing and reconciliation |
| M3 | Correlated telemetry, alerting and independent business visibility |
| M4 | Safe recovery, failover and independent recovery assurance |
| M5 | All 19 scenarios validated; integrated quality, security and operational acceptance |
| M6 | Production validation, simulation removal, 14-day Warranty and accepted handover |

Cybersecurity extends existing workstreams and services; no new workstream or permanent microservice is planned. Independent security clearance and continuous assurance remain mandatory. Contract-first design, reviewed interfaces and schemas, incremental integration and independent testing protect downstream delivery. Detailed activity dependencies and acceptance conditions reside in the governance registers.

### 4. Schedule and resource plan

Baseline calendar: 40h/week, Monday–Friday, eight hours/day. Candidate human effort: 581h, no effort contingency. Warranty includes one hour of monitoring on each of 14 calendar days (including weekends); final acceptance follows the observation window. Dates are provisional. Technical float is not usable resource-constrained slack. Human effort, machine workload and elapsed duration remain separate. [Detailed WBS](../00-program-governance/registers/wbs.csv).

### 5. Financial plan and business case

![Investment comparison](assets/program-plan/investment.svg)

![Annual financial model](assets/program-plan/benefits.svg)

![Cumulative financial benefit](assets/program-plan/cumulative-benefit.svg)

Year 0 represents the project investment; Years 1–5 represent full operating years after Warranty. Payback assumes uniform net benefit accrual.

| Financial measure | Approved planning estimate |
|---|---:|
| Business project funding through Warranty | $280,000 |
| Combined Technology and Business recurring support | $55,000/year |
| Annual gross benefit | $163,500 |
| Annual net benefit | $108,500 |
| Five-year total cost of ownership | $555,000 |
| Five-year net financial return | $262,500 |
| Five-year ROI* / payback | 93.75% / 2.58 years |

* ROI — Return on Investment: (five years of net operating benefit minus initial investment) divided by initial investment.

All amounts are hypothetical. The incremental $30,000 annual cybersecurity benefit requires non-overlapping loss-category validation in INI-002. The $280,000 L2 estimate includes contingency; team effort, labor and infrastructure breakdown, and recurring Technology/Business funding split remain subject to G2 reconciliation. Local simulation effort is separate from enterprise costing. The historical L0 estimate is not a like-for-like comparison after scope expansion.

### 6. Program risk and governance

![Risk profile](assets/program-plan/risk-profile.svg)

Current GOV-001 inventory: 29 risks (19 architecture and 10 program); live registers are authoritative for assumptions, issues and dependencies. Target residual ratings are not demonstrated outcomes. Priority exposures include infrastructure capacity, unknown external payment outcomes and single-resource dependency; database recovery time also remains High at target residual.

Risk scores use probability × impact on a five-point scale: Low 1–4, Medium 5–9, High 10–25. Scores 17–25 escalate immediately; High risks are reviewed twice weekly; High issues daily; integrated governance weekly. Mandatory integrity, security and acceptance conditions cannot be waived through risk acceptance.

The Program Owner approves material scope, schedule and cost changes. The live [Governance Command Centre](../00-program-governance/GOV-001-command-centre.md) provides register-driven reporting; [approved exceptions](PLN-005-tpmo-exception-register.md) define simplified governance. Live registers are authoritative.

### 7. Baseline conditions and approval

Delivery baseline approved December 14, 2026. G2 authorizes Execution. Dynamic scheduling is deferred; existing fixed sequence remains authoritative. Financial sensitivity excluding incremental cyber benefits: 3.56-year payback; target 2.58 years remains hypothetical.

Acceptance requires all 19 resilience scenarios, mandatory requirement coverage, independent technical, business, financial and security recovery evidence, financial integrity, security clearance and operational readiness at the applicable gates. Production validation and simulation removal precede the mandatory Warranty period; closure requires accepted stability and operational handover.

**Approval:** Program Owner, December 14, 2026 — approved delivery and financial baseline.

### 8. Baseline V2 release implementation — 2026-12-28

The approved Baseline V2 WBS and traceability artifacts are activated in GOV-001. The release roadmap is R1 — GMT + Foundational Resilience (February 26, 2027), R2 — Wire + Distributed Resilience (March 31, 2027), R3 — Enterprise + Cyber Resilience (April 29, 2027), and G4 — Program Closure (April 30, 2027).

All 278 WBS records remain available, including roll-ups and historical actual fields. Governance calculations use 244 non-roll-up records and 685.5 hours; the raw 1,298-hour source total is disclosed separately because it includes 612.5 hours repeated in 34 roll-up rows. Historical reporting uses the December 27 control figures: 56.066667h WBS actual, 25.5h non-WBS actual, 81.566667h total actual and 596.5h approved remaining effort. The plan retains all mandatory security controls, original requirements, release-specific cumulative regression, G3 authorization, production validation, cleanup and operational handover.

Capacity and funding are not inferred from the schedule. The active projection register records the unapproved capacity/funding exposure: CAD 233,000 currently registered versus CAD 274,932 indicative V2 effort at the existing blended rate. Program Owner approval is required before publication or any commitment to additional funding. WBS execution may continue only where dependencies and existing authorizations permit.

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

## Baseline V2 — Active integrated delivery controls

### Approved release roadmap

| Release | Scope | Approved production target |
|---|---|---|
| R1 | GMT + Foundational Resilience | 2027-02-26 |
| R2 | Wire + Distributed Resilience | 2027-03-31 |
| R3 | Enterprise + Cyber Resilience | 2027-04-29 |
| G4 | Consolidated Program Closure | 2027-04-30 |

### Integrated effort baseline

| Measure | Hours |
|---|---:|
| Approved baseline | 685.5 |
| Historical WBS actual | 56.0667 |
| Historical non-WBS actual | 25.5 |
| Total recorded actual at approval | 81.5667 |
| Approved remaining effort | 596.5 |
| Forecast total at approval | 678.0667 |
| Earned effort at approval | 89.5 |
| Net earned effort variance | +7.9333 |
| Forecast effort variance | -7.4333 |

The active WBS contains 278 records, including 34 roll-up
records excluded from additive effort calculations.

The authoritative traceability register contains 1,119
release-specific records. Engineering completion and formal
requirement acceptance remain separate.

### Release transition and acceptance

| Release | Transition starts | KT sign-off | G3 and planned exit |
|---|---|---|---|
| R1 | 2027-02-10 | 2027-02-25 | 2027-02-26 |
| R2 | 2027-02-23 | 2027-03-30 | 2027-03-31 |
| R3 | 2027-03-22 | 2027-04-28 | 2027-04-29 |

Each release requires at least fourteen calendar days of
operational transition before G3 authorization.

Release-day deployment and validation are separate activities.
Successful validation is followed by temporary testing
runtime and permission removal, post-cleanup regression
and formal production exit.

Failed exit conditions require controlled support,
remediation or rollback. No standalone Warranty phase applies.

### Capacity and recovery controls

The approved baseline dates remain unchanged.

The optimistic eight-hour weekday scenario indicates 712
gross hours, 115.5 hours gross headroom and an 80.5-hour
cumulative shortfall through February.

These figures are illustrative, not a resource-constrained
approved forecast. Additional working hours are not authorized.

| Milestone | Approved baseline | Illustrative capacity exposure |
|---|---|---|
| R1 G3 | 2027-02-26 | 2027-03-12 |
| R1 exit | 2027-02-26 | 2027-03-15 |
| R2 G3 and exit | 2027-03-31 | 2027-04-08 |
| R3 G3 | 2027-04-29 | 2027-04-29 |
| R3 exit | 2027-04-29 | 2027-04-30 |
| G4 closure | 2027-04-30 | 2027-04-30 |

The illustrative scenario does not establish sufficient
transition or consolidated closure capacity.

### Foundation recovery

LIFE-M1 remains on HOLD. ISS-016, ISS-017 and ISS-018
remain open.

The mandatory WBS-004.03 to WBS-014.01 dependency has
been restored. Technical acceptance remains outstanding.

| Checkpoint | Management action |
|---|---|
| 2027-01-04 | Upstream patch availability and recovery forecast |
| 2027-01-08 | Foundation recovery readiness |
| 2027-01-11 | Contingency and resequencing decision |

DEC-038 remains authoritative. The original January 14
dependency exposure is historical; the current successor
baseline starts January 11.

Independent engineering remains subject to existing
activity-specific conditional authorization. No blanket
sequencing waiver is established.

### Approved funding

| Financial measure | CAD |
|---|---:|
| Historical V1 modeled delivery budget | 233,000.00 |
| Historical V1 contingency | 46,600.00 |
| Historical V1 funding envelope | 279,600.00 |
| V2 modeled baseline delivery cost | 274,907.92 |
| Modeled consumption at approval | 32,710.90 |
| Modeled remaining delivery cost | 239,216.01 |
| Forecast base cost at approval | 271,926.91 |
| Approved contingency reserve | 54,385.38 |
| Approved V2 funding envelope | 326,312.29 |
| Funding increase from V1 | 46,712.29 |
| Forecast saving against modeled V2 baseline | 2,981.01 |
| Reserve utilized | 0.00 |

### Governance authority

Existing G1 and G2 approvals remain historical and valid.
G3 authorization is release-specific. G4 is consolidated
program closure.

All nineteen scenarios, the minimum 57 formal executions,
applicable cumulative regression, independent recovery
assurance and mandatory financial and security controls
remain required.

Earlier single-release schedule, Warranty and G5/G6
provisions are superseded by these active V2 controls.

[Authoritative WBS](../00-program-governance/registers/wbs.csv)
· [Traceability](../00-program-governance/registers/traceability.csv)
· [Executive Command Centre](../00-program-governance/GOV-001-command-centre.md)
