# Enterprise Resilience Simulation Program

<!-- BASELINE-V2-PRECEDENCE -->
> **Baseline V2 — Active delivery baseline.** See [Baseline V2 — Financial and feasibility reconciliation](#baseline-v2--financial-and-feasibility-reconciliation). The approved V2 amendment takes precedence over superseded V1 dates, financial estimates, single-release sequencing and standalone Warranty or G5/G6 provisions. Original mandatory requirements, technical controls and historical approval records remain retained. Integrated publication acceptance is pending.

## Opportunity & Feasibility Assessment

| Document Control | Details |
|---|---|
| Document ID | INI-002 |
| Version | 1.0 |
| Phase | 01 — Initiation |
| Business Domain | International Payments |
| Document Owner | Program Owner / Staff TPM |
| Content Status | Approved |
| Formal Authorization | G1 Conditional GO — Planning authorized (2026-12-08) |
| Currency | CAD |

*Disclaimer: The Enterprise Resilience Simulation Program is an independently developed personal engineering project applying enterprise architecture and technical program management practices. All business scenarios, historical financial figures, transaction volumes, cost estimates and projected benefits are hypothetical and do not represent any actual financial institution. Technical measurements and test results, where reported, are derived from actual simulation execution unless explicitly stated otherwise.*

---

## Executive Summary

The Enterprise Resilience Simulation Program proposes an integrated resilience capability for the International Payments line of business, encompassing Global Money Transfer (GMT) and International Wire Payments.

The opportunity is to strengthen business continuity, customer experience, operational visibility, transaction integrity and recovery assurance through proactive detection, automated resilience mechanisms and timely operational intervention.

![Projected financial impact of resilience improvements: $540,000 baseline annual loss compared with $406,500 projected loss and $133,500 projected benefit after implementation.](assets/financial-impact-summary.svg)

### Supporting financial indicators

**L0 implementation investment — $410,000**<br>
*$205K base + $205K contingency*

**Annual operating cost — $50,000**

**Projected annual net financial benefit — $83,500**<br>
*$133,500 − $50,000*

**Projected payback period — 4.91 years**<br>
*$410,000 ÷ $83,500*

**Projected cumulative ROI — 5 years: 1.14%**<br>
*($667,500 − $660,000) ÷ $660,000 × 100*

**Overall feasibility assessment — Feasible in principle**<br>
*Subject to detailed planning and technical validation.*

Annual payment transaction volume remains 1,000,000; current and projected transaction success rates remain 99.50% and 99.59%, respectively. The targeted technical failure reduction remains 30% and is detailed in the transaction and benefit sections below.

The assessment supported progression to Planning. G1 Conditional GO was approved on 2026-12-08; Initiation is closed and Planning is authorized. GOV-001 remains deferred under accepted EXC-001 and is required before G2.

---

## 1. Business Opportunity

### 1.1 Business Context

International Payments services depend on interconnected digital channels, payment processing applications, infrastructure and external service providers.

Disruptions within these dependencies may result in unsuccessful transactions, interrupted customer journeys, additional operational expenditure and financial losses.

Component-level monitoring alone may not provide sufficient visibility into the overall health of critical business services.

### 1.2 Capability Enhancement Opportunities

| Dimension | Opportunity |
|---|---|
| Business Visibility | Strengthen correlation between technical health and business service availability. |
| Proactive Detection | Identify emerging operational disruptions before significant customer impact. |
| Operational Intervention | Enable timely and coordinated responses to service degradation. |
| Service Continuity | Strengthen failure isolation and automated service protection. |
| Recovery Assurance | Correlate technical restoration, business service recovery and transaction integrity. |
| Financial Visibility | Improve understanding of the financial impact associated with service disruptions. |

### 1.3 Business Scope

| Payment Product | Annual Transaction Volume | Business Capability |
|---|---:|---|
| Global Money Transfer (GMT) | 800,000 | International remittances and cross-border transfers. |
| International Wire Payments | 200,000 | International bank-to-bank payments. |
| Total | 1,000,000 | International Payments LOB. |

The selected products provide opportunities to reuse common capabilities while preserving product-specific processing requirements.

---

## 2. Historical Financial Impact

### 2.1 Historical Incident and Financial Loss Baseline

| Year | Operational Incidents | Estimated Financial Loss |
|---|---:|---:|
| 2021 | 8 | $360,000 |
| 2022 | 9 | $405,000 |
| 2023 | 10 | $450,000 |
| 2024 | 11 | $495,000 |
| 2025 | 12 | $540,000 |
| Five-year total | 50 | $2,250,000 |
| Annual average | 10 | $450,000 |

![Historical annual financial loss, 2021–2025, in CAD.](assets/historical-financial-loss.svg)

The hypothetical historical model assumes an average financial loss of $45,000 per incident.

The most recent completed financial year, 2025, establishes the baseline for the investment assessment.

### 2.2 Financial Loss Categories

| Category | 2025 Annual Financial Loss |
|---|---:|
| Permanently lost transaction revenue | $15,600 |
| Incident response and recovery | $240,000 |
| SLA penalties | $120,000 |
| Customer compensation | $90,000 |
| Investigation and reconciliation | $74,400 |
| Total | $540,000 |

The financial model distinguishes transaction value affected by a disruption from actual financial loss.

Successfully retried or recovered transactions are not automatically classified as permanently lost revenue. Direct unrecoverable transaction funds are not included in the current baseline.

---

## 3. Options Assessment

| Evaluation Dimension | OP01 — Maintain Current State | OP02 — Targeted Improvements | OP03 — Integrated Resilience |
|---|---|---|---|
| Implementation Investment | Low | Moderate | High |
| Implementation Complexity | Low | Moderate | High |
| Business Visibility | Limited | Partial | Comprehensive |
| Proactive Detection | Limited | Improved | Integrated |
| Service Continuity | Limited enhancement | Targeted enhancement | End-to-end enhancement |
| Recovery Assurance | Limited | Partial | Integrated |
| Strategic Alignment | Low | Moderate | High |
| Recommendation | Not preferred | Alternative | Preferred |

### 3.1 Recommended Option

OP03 — Integrated Resilience is the preferred option.

The integrated approach connects customer experience, business service health, technical observability, operational intervention, transaction integrity and recovery assurance.

Incremental implementation will be used to manage complexity and delivery risk.

The options assessment is preliminary and qualitative. Detailed architecture, cost and delivery validation will be completed during Planning.

---

## 4. Expected Benefits

### 4.1 Transaction Performance Baseline

| Payment Product | Annual Attempts | Successful | Unsuccessful | Success Rate |
|---|---:|---:|---:|---:|
| GMT | 800,000 | 796,000 | 4,000 | 99.50% |
| International Wire Payments | 200,000 | 199,000 | 1,000 | 99.50% |
| Total | 1,000,000 | 995,000 | 5,000 | 99.50% |

### 4.2 Transaction Failure Classification

| Failure Category | Classification | Share of Unsuccessful Transactions | Annual Volume |
|---|---|---:|---:|
| Insufficient funds | Business rejection | 15% | 750 |
| Invalid beneficiary | Business rejection | 10% | 500 |
| Compliance or fraud rejection | Business rejection | 15% | 750 |
| Downstream service unavailable | Technical failure | 20% | 1,000 |
| Service timeout | Technical failure | 15% | 750 |
| Application or infrastructure failure | Technical failure | 10% | 500 |
| Resource saturation | Technical failure | 10% | 500 |
| Transaction inconsistency | Technical failure | 5% | 250 |
| Total | | 100% | 5,000 |

![Annual unsuccessful transactions split between business rejections and technical failures.](assets/transaction-outcomes.svg)

| Classification | Volume | Share |
|---|---:|---:|
| Legitimate business rejections | 2,000 | 40% |
| Potentially addressable technical failures | 3,000 | 60% |

Legitimate business rejections are excluded from the resilience benefit calculation.

### 4.3 Projected Transaction Improvement

The financial model assumes a 30% reduction in technical transaction failures.

| Performance Indicator | Baseline | Projected |
|---|---:|---:|
| Annual transaction attempts | 1,000,000 | 1,000,000 |
| Successful transactions | 995,000 | 995,900 |
| Business rejections | 2,000 | 2,000 |
| Technical failures | 3,000 | 2,100 |
| Total unsuccessful transactions | 5,000 | 4,100 |
| Transaction success rate | 99.50% | 99.59% |
| Technical failure rate | 0.30% | 0.21% |

![Annual technical failures, baseline versus projected.](assets/technical-failures.svg)

| Expected Improvement | Projection |
|---|---:|
| Technical failures avoided annually | 900 |
| Technical failure reduction | 30% |
| Overall unsuccessful transaction reduction | 18% |
| Transaction success rate improvement | 0.09 % |

### 4.4 Transaction Revenue Protection

| Measure | GMT | International Wire |
|---|---:|---:|
| Annual technical failures | 2,400 | 600 |
| Technical failures avoided | 720 | 180 |
| Average transaction value | $2,500 | $25,000 |
| Net revenue per completed transaction | $15 | $40 |
| Permanent abandonment assumption | 30% | 20% |
| Permanently lost transactions prevented | 216 | 36 |
| Annual revenue protected | $3,240 | $1,440 |

Total projected annual transaction revenue protected: $4,680.

Transaction principal values are not treated as financial losses or recovered revenue.

### 4.5 Projected Annual Financial Benefits

| Financial Loss Category | Baseline | Assumed Reduction | Annual Benefit |
|---|---:|---:|---:|
| Permanently lost transaction revenue | $15,600 | 30% | $4,680 |
| Incident response and recovery | $240,000 | 25% | $60,000 |
| SLA penalties | $120,000 | 20% | $24,000 |
| Customer compensation | $90,000 | 25% | $22,500 |
| Investigation and reconciliation | $74,400 | 30% | $22,320 |
| Total | $540,000 | 24.72% | $133,500 |

![Projected annual financial benefit by category, in CAD.](assets/financial-benefits-by-category.svg)

| Financial Indicator | Projection |
|---|---:|
| Baseline annual financial loss | $540,000 |
| Annual gross financial benefit | $133,500 |
| Residual annual financial loss | $406,500 |
| Overall financial loss reduction | 24.72% |
| Five-year gross financial benefit | $667,500 |

Financial reduction assumptions are independently estimated for each loss category and require validation.

Operational capacity released through reduced incident management effort shall be distinguished from directly realizable cash savings.

### 4.6 Business and Operational Benefits

| ID | Benefit Dimension | Measurement Focus |
|---|---|---|
| BB01 | Business visibility | Critical business service and customer journey coverage. |
| BB02 | Proactive detection | Mean time to detect and lead time before business impact. |
| BB03 | Service continuity | Transaction failures, impacted journeys and disruption duration. |
| BB04 | Operational intervention | Intervention time and effectiveness. |
| BB05 | Recovery assurance | Technical recovery and business recovery times. |
| BB06 | Transaction integrity | Lost, duplicate and unreconciled transactions. |
| BB07 | Engineering sustainability | Resource consumption, operating effort and maintainability. |
| BB08 | Financial resilience | Estimated financial losses avoided. |

### 4.7 Benefits Validation Approach

| Phase | Benefits Validation Activity |
|---|---|
| Planning | Define baselines, measurement methods, targets and traceability. |
| Execution | Collect incremental engineering and simulation evidence. |
| Pre-Production | Conduct controlled baseline and post-resilience experiments. |
| Production | Validate operational effectiveness within the deployed simulation. |
| Warranty | Assess initial outcomes and refine long-term benefit projections. |

Actual simulation measurements will be combined with documented hypothetical financial assumptions.

Long-term projected enterprise benefits shall not be represented as realized financial savings.

---

## 5. Investment & Financial Assessment

### 5.1 Investment Estimation Framework

| Estimate | Purpose | Contingency |
|---|---|---:|
| L0 | Preliminary top-down investment assessment during Initiation. | 100% |
| L2 | Detailed bottom-up estimate during Planning. | 20% |
| Approved Baseline | Investment baseline established at G2. | As approved |
| Actual Cost | Recorded expenditure and final cost assessment. | Not applicable |

Unused contingency shall not be classified as actual expenditure.

### 5.2 L0 Implementation Investment

| Investment Component | Base Estimate |
|---|---:|
| Architecture and design | $20,000 |
| Application engineering | $45,000 |
| Infrastructure and platform engineering | $30,000 |
| Observability and resilience engineering | $30,000 |
| Integration and quality engineering | $20,000 |
| Information security and operational readiness | $15,000 |
| Technology subtotal | $160,000 |
| Business engagement | $20,000 |
| Program management | $25,000 |
| Base implementation estimate | $205,000 |
| L0 contingency — 100% | $205,000 |
| Total L0 implementation investment | $410,000 |

![Base implementation estimate by investment component.](assets/investment-breakdown.svg)

The L0 estimate reflects the narrowed International Payments scope and remains subject to detailed bottom-up validation.

### 5.3 Annual Operating Cost

| Operating Cost Component | Annual Estimate |
|---|---:|
| SRE and operational support | $15,000 |
| Software maintenance and engineering | $10,000 |
| Infrastructure and hosting | $10,000 |
| Software licensing and subscriptions | $5,000 |
| Software and infrastructure capital expenditure | $5,000 |
| Business operations | $5,000 |
| Total annual recurring expenditure | $50,000 |

The annual recurring expenditure comprises $45,000 in indicative operating expenditure and $5,000 in indicative capital expenditure.

The financial model uses cash expenditure without separately adding depreciation. Actual capital expenditure may occur unevenly across financial years.

### 5.4 Investment Return

| Financial Indicator | Year 1 | Cumulative — 5 Years |
|---|---:|---:|
| Gross financial benefits | $133,500 | $667,500 |
| Implementation investment | $410,000 | $410,000 |
| Recurring expenditure | $50,000 | $250,000 |
| Total cost of ownership | $460,000 | $660,000 |
| Net financial benefit | -$326,500 | $7,500 |
| Projected cumulative ROI | -70.98% | 1.14% |

| Additional Financial Indicator | Projection |
|---|---:|
| Annual net recurring benefit | $83,500 |
| Projected payback period | 4.91 years |

![Projected cumulative net financial benefit from year zero through year five.](assets/cumulative-net-benefit.svg)

The baseline assumes constant annual benefits and recurring expenditure, full consumption of the L0 contingency and undiscounted cash flows.

Benefits are assumed to commence from operational commencement. Inflation, taxation and the time value of money are excluded.

### 5.5 Financial Sensitivity

| Scenario | Projected Cumulative ROI — 5 Years |
|---|---:|
| Annual benefits increase by 10% | 11.25% |
| Implementation cost decreases by 10% | 7.84% |
| L0 baseline | 1.14% |
| Implementation cost increases by 10% | -4.78% |
| Annual benefits decrease by 10% | -8.98% |

Each sensitivity scenario changes one variable while holding the remaining assumptions constant.

### 5.6 Business Growth Opportunity

The conservative baseline does not incorporate future transaction volume growth.

Increasing International Payments volumes may increase the financial benefits associated with improved resilience without requiring a proportional increase in operating expenditure.

| Illustrative Annual Benefit Growth | Projected Payback | Projected 5-Year ROI |
|---|---:|---:|
| 0% — baseline | 4.91 years | 1.14% |
| 10% | 3.93 years | 23.50% |
| 20% | 3.43 years | 50.54% |

The growth scenarios assume annual gross benefits increase from Year 2, with implementation and recurring expenditure held constant.

These scenarios are illustrative sensitivities, not approved business growth forecasts.

Transaction growth, operating cost implications and revised benefit projections shall be assessed during Planning.

---

## 6. Recommendation & Assumptions

### 6.1 Business Recommendation

Proceed with OP03 — Integrated Resilience for the International Payments line of business. G1 Conditional GO was approved on 2026-12-08 and Planning is authorized.

The investment demonstrates positive long-term financial potential under conservative baseline assumptions.

Transaction growth, improved cost certainty and strategic resilience benefits may further strengthen investment viability.

The investment decision shall be reassessed at G2 using the detailed L2 estimate and refined financial projections.

### 6.2 Key Financial Assumptions

| ID | Assumption |
|---|---|
| FA01 | The hypothetical 2025 historical financial loss establishes the investment baseline. |
| FA02 | Technical transaction failures can be reduced by 30%. |
| FA03 | Financial reduction assumptions require independent validation by loss category. |
| FA04 | The L0 estimate will be replaced by a detailed L2 estimate during Planning. |
| FA05 | Annual recurring expenditure is initially estimated at $50,000. |
| FA06 | The baseline assumes constant annual benefits and undiscounted cash flows. |
| FA07 | Benefits commence from operational commencement. |
| FA08 | Shared International Payments capabilities may reduce implementation complexity and cost. |

### 6.3 Key Business Case Risks

| Risk | Mitigation |
|---|---|
| Lower-than-projected benefits | Validate resilience effectiveness through controlled experiments. |
| Higher implementation expenditure | Establish bottom-up L2 cost estimates. |
| Higher recurring expenditure | Assess operating model and infrastructure requirements. |
| Overestimated shared capabilities | Validate architecture and product-specific requirements. |
| Limited financial headroom | Reassess ROI, payback and growth sensitivities at G2. |

Risks and assumptions shall be maintained within the Program Governance & Control Workbook.

---

## 7. Feasibility Assessment

### 7.1 FE01 — Technical Feasibility

| Capability | Feasibility |
|---|---|
| GMT and International Wire Payments | High |
| Shared payment orchestration | High |
| Technical observability | High |
| Business observability | High |
| Controlled failure injection | High |
| Automated resilience mechanisms | High |
| Human-led operational intervention | High |
| Database failover | Moderate |
| Logical regional failover | Moderate |
| Transaction integrity and reconciliation | Moderate |
| Financial impact assessment | High |

![Technical feasibility across 11 capabilities: eight high and three moderate.](assets/feasibility-capabilities.svg)

The proposed capabilities are achievable using established engineering patterns and open-source technologies.

Database failover, regional simulation and transaction integrity require particular attention during detailed design and implementation.

All eight resilience scenarios are retained, subject to implementation prioritization during Planning.

Assessment outcome: Feasible in principle.

### 7.2 FE02 — Infrastructure Feasibility

The platform will operate within a local-first, containerized development environment.

| Infrastructure Component | Assessment |
|---|---|
| Development environment | VS Code available |
| Source control | Git and GitHub available |
| Container runtime | Docker operational |
| Container orchestration | Docker Compose available |
| Application services | Local containerized deployment |
| Database and messaging | Resource-constrained local deployment |
| Observability | Local metrics, logs and tracing services |
| Regional simulation | Logically isolated environments |
| Load generation | Configurable synthetic workloads |
| Mandatory cloud infrastructure | Not required |

#### Verified Environment

| Specification | Verified Value |
|---|---|
| Processor | Apple M1 — ARM64 |
| Physical RAM | 16 GB |
| Total storage | 245 GB |
| Available storage | 112 GB |
| macOS | 27.2.1 |
| Git | 2.54.0 |
| Docker Engine | 29.9.2 |
| Docker Compose | v5.6.1 |
| Docker CPU allocation | 8 CPUs |
| Docker memory capacity | 7.75 GiB |

#### Indicative Memory Budget

| Component | Indicative Allocation |
|---|---:|
| macOS and background processes | 4 GB |
| VS Code and browser | 2 GB |
| Frontend and backend services | 1 GB |
| Database and replicas | 2 GB |
| Messaging and caching | 0.5 GB |
| Observability stack | 2 GB |
| Failure injection and load generation | 0.5 GB |
| Available headroom | 4 GB |
| Total | 16 GB |

![Indicative physical memory budget: six GB for OS and development, six GB for the simulation stack and four GB headroom.](assets/memory-budget.svg)

The memory budget is indicative and does not represent measured application resource consumption.

Resource utilization will be managed through lightweight services, configurable workloads, limited telemetry retention and selective activation of infrastructure components.

ARM64 compatibility and concurrent workload consumption will be validated incrementally during development.

Assessment outcome: Conditionally feasible.

No additional hardware investment or mandatory cloud expenditure is currently identified.

### 7.3 FE03 — Delivery Capacity & Schedule Feasibility

| Delivery Parameter | Approved Planning Assumption |
|---|---:|
| Weekly delivery capacity | 20 hours |
| Production release target | 6 weeks |
| Program closure target | 8 weeks |
| Gross pre-release capacity | 120 hours |
| Pre-release schedule contingency | 15% |
| Net planned pre-release capacity | 102 hours |
| Warranty capacity | 40 hours |
| Total program capacity | 160 hours |

#### Indicative Phase Allocation

| Phase | Duration | Gross Capacity |
|---|---:|---:|
| Initiation | 0.5 weeks | 10 hours |
| Planning | 1 week | 20 hours |
| Execution | 3.5 weeks | 70 hours |
| Pre-Production | 0.75 weeks | 15 hours |
| Production | 0.25 weeks | 5 hours |
| Warranty | 2 weeks | 40 hours |
| Total | 8 weeks | 160 hours |

![Program capacity distribution across initiation and planning, execution, pre-production and production, and warranty.](assets/program-capacity.svg)

The 18-hour pre-release contingency is included within the gross 120-hour capacity and is not additional capacity.

The phase allocations are indicative and shall be validated through bottom-up estimation.

Incremental engineering, shared capabilities, AI-assisted development and continuous integration and testing will support delivery efficiency.

Assessment outcome: Conditionally feasible.

Schedule risk remains Moderate–High until detailed effort estimates are established.

### 7.4 FE04 — Operational & Maintenance Feasibility

The platform will adopt an independently operable, local-first and on-demand operating model.

| Operational Capability | Proposed Approach |
|---|---|
| Environment management | Centralized startup and shutdown commands. |
| Simulation management | Controlled failure injection and recovery. |
| Operational monitoring | Integrated technical and business dashboards. |
| Environment reset | Restore synthetic data and baseline state. |
| Troubleshooting | Correlated metrics, logs and traces. |
| Operational documentation | Concise runbooks and troubleshooting guides. |
| Software maintenance | Version-controlled dependencies and configuration. |
| Regression validation | Automated critical journey and resilience tests. |
| Long-term maintainability | Modular architecture and minimal dependencies. |

#### Indicative Operational Acceptance Criteria

| Metric | Proposed Target |
|---|---|
| Complete environment startup | Within 5 minutes |
| Environment shutdown | Within 2 minutes |
| Simulation baseline reset | Within 2 minutes |
| Scenario initiation | Command Centre UI |
| Scenario repeatability | All eight resilience scenarios |
| Mandatory recurring hosting cost | $0 |
| Routine maintenance effort | Maximum 2 hours per month |

These targets apply to the personal simulation platform, not the hypothetical enterprise operating model.

Quantitative targets will be refined during Planning and validated during Pre-Production.

Assessment outcome: Feasible in principle.

### 7.5 FE05 — Financial Feasibility

| Financial Indicator | Assessment |
|---|---|
| L0 implementation investment | $410,000 |
| Annual gross benefit | $133,500 |
| Annual recurring expenditure | $50,000 |
| Annual net recurring benefit | $83,500 |
| Projected cumulative ROI — 5 years | 1.14% |
| Projected payback period | 4.91 years |
| Growth-adjusted benefits | Subject to Planning validation |
| Personal project hardware investment | No additional investment currently identified |
| Mandatory cloud expenditure | $0 |

The investment demonstrates positive long-term financial potential under conservative assumptions.

Increasing transaction volumes, improved cost certainty and strategic resilience benefits may strengthen investment viability.

Financial feasibility supports progression to Planning. Detailed investment validation shall be completed at G2.

Assessment outcome: Conditionally feasible.

### 7.6 Consolidated Feasibility Assessment

| ID | Assessment Dimension | Outcome |
|---|---|---|
| FE01 | Technical | Feasible in principle |
| FE02 | Infrastructure | Conditionally feasible |
| FE03 | Delivery capacity and schedule | Conditionally feasible |
| FE04 | Operational and maintenance | Feasible in principle |
| FE05 | Financial | Conditionally feasible |

![Consolidated feasibility across five dimensions.](assets/feasibility-summary.svg)

No critical feasibility blocker has been identified.

The program is assessed as conditionally feasible. Initiation is closed and Planning is authorized under the G1 Conditional GO approved on 2026-12-08.

### 7.7 Outstanding Validation Activities

| Validation Activity | Target Phase |
|---|---|
| Repository readiness and synchronization | Complete — Initiation |
| Detailed architecture and technology selection | Planning |
| Bottom-up effort and schedule estimation | Planning |
| L2 implementation investment estimate | Planning |
| Growth-adjusted financial projections | Planning |
| Operational acceptance criteria | Planning |
| Infrastructure resource consumption | Execution |
| Resilience and recovery effectiveness | Execution / Pre-Production |

Infrastructure validation will be performed proportionately during development without introducing a separate infrastructure approval gate.

---

## Appendix A — Financial Calculation Methodology

### A.1 Historical Financial Loss

Average financial loss per incident:

    $2,250,000 / 50 incidents = $45,000

2025 annual financial loss:

    12 incidents × $45,000 = $540,000

### A.2 Transaction Failure Reduction

Annual technical failures:

    5,000 unsuccessful transactions × 60% = 3,000

Technical failures avoided:

    3,000 × 30% = 900

Residual technical failures:

    3,000 - 900 = 2,100

Projected unsuccessful transactions:

    2,100 technical failures + 2,000 business rejections = 4,100

Projected transaction success rate:

    (1,000,000 - 4,100) / 1,000,000 × 100 = 99.59%

Overall unsuccessful transaction reduction:

    900 / 5,000 × 100 = 18%

### A.3 Transaction Revenue Protection

GMT:

    2,400 technical failures × 30% reduction = 720

    720 × 30% permanent abandonment = 216

    216 × $15 net revenue = $3,240

International Wire Payments:

    600 technical failures × 30% reduction = 180

    180 × 20% permanent abandonment = 36

    36 × $40 net revenue = $1,440

Total annual transaction revenue protected:

    $3,240 + $1,440 = $4,680

Baseline annual permanently lost transaction revenue:

    GMT: 2,400 × 30% × $15 = $10,800

    Wire: 600 × 20% × $40 = $4,800

    Total = $15,600

### A.4 Annual Gross Financial Benefit

    Transaction revenue protection = $4,680
    Incident response and recovery = $60,000
    SLA penalties avoided = $24,000
    Customer compensation avoided = $22,500
    Investigation and reconciliation = $22,320

    Total annual gross financial benefit = $133,500

Overall financial loss reduction:

    $133,500 / $540,000 × 100 = 24.72%

Residual annual financial loss:

    $540,000 - $133,500 = $406,500

### A.5 Implementation Investment

    Base implementation estimate = $205,000

    L0 contingency = $205,000 × 100% = $205,000

    Total L0 investment = $410,000

### A.6 Annual Net Recurring Benefit

    Annual gross benefit - Annual recurring expenditure

    $133,500 - $50,000 = $83,500

### A.7 Total Cost of Ownership

Year 1:

    $410,000 + $50,000 = $460,000

Five years:

    $410,000 + ($50,000 × 5) = $660,000

### A.8 Return on Investment

Formula:

    ROI = (Total Benefits - Total Costs) / Total Costs × 100

Year 1:

    ($133,500 - $460,000) / $460,000 × 100

    = -70.98%

Five years:

    Total benefits = $133,500 × 5 = $667,500

    ($667,500 - $660,000) / $660,000 × 100

    = 1.14%

### A.9 Payback Period

    Implementation investment / Annual net recurring benefit

    $410,000 / $83,500 = 4.91 years

### A.10 Cumulative Financial Projection

| Year | Annual Gross Benefit | Recurring Expenditure | Cumulative Net Benefit |
|---|---:|---:|---:|
| 0 | $0 | $0 | -$410,000 |
| 1 | $133,500 | $50,000 | -$326,500 |
| 2 | $133,500 | $50,000 | -$243,000 |
| 3 | $133,500 | $50,000 | -$159,500 |
| 4 | $133,500 | $50,000 | -$76,000 |
| 5 | $133,500 | $50,000 | $7,500 |

### A.11 Growth Sensitivity Methodology

For annual benefit growth rate g:

    Gross benefit in Year n = $133,500 × (1 + g)^(n - 1)

    Annual net benefit = Gross benefit - $50,000

    Cumulative net benefit = Sum of annual net benefits - $410,000

    Five-year ROI = Cumulative net benefit / $660,000 × 100

Growth-adjusted payback is estimated by interpolating within the year in which cumulative net benefit becomes positive.

The growth model is illustrative and assumes financial benefits grow proportionally with transaction volumes.

---

## Appendix B — Environment Readiness Evidence

### B.1 Verification Commands

```bash
sw_vers
git --version
docker --version
docker compose version
docker info --format '{{.NCPU}} CPUs, {{.MemTotal}} bytes RAM'
```

### B.2 Verification Results

```text
ProductName: macOS
ProductVersion: 27.2.1
BuildVersion: 26B131

git version 2.54.0 (Apple Git-157)

Docker version 29.9.2, build a82e528

Docker Compose version v5.6.1

8 CPUs, 8319705088 bytes RAM
```

### B.3 Readiness Checklist

| Verification Item | Status |
|---|---|
| Hardware capacity assessment | Complete |
| Available storage assessment | Complete |
| VS Code availability | Complete |
| Git installation | Complete |
| Docker Engine availability | Complete |
| Docker Compose availability | Complete |
| Docker resource allocation | Complete |
| Local repository initialization | Complete |
| Repository directory structure | Complete |
| GitHub remote creation | Complete |
| Initial artifact publication | Complete |
| Local and remote synchronization | Complete |

The essential local development environment has been verified. Full application-stack compatibility and actual concurrent resource consumption remain subject to development validation.

---

## Related Program Artifacts

| ID | Artifact |
|---|---|
| INI-001 | [Program Charter](INI-001-program-charter.md) |
| GOV-001 | Program Governance & Control Workbook |
| PLN-001 | Integrated Program Plan — to be established during Planning |

---

## Document Revision History

| Version | Date | Description |
|---|---|---|
| 1.1 | 2026-12-08 | Status aligned to G1 Conditional GO: Initiation closed and Planning authorized; repository publication and synchronization complete; GOV-001 deferred under accepted EXC-001 before G2. |

---

*Enterprise Resilience Simulation Program | INI-002 | Version 1.0*

## Baseline V2 feasibility reconciliation — 2026-12-28

Baseline V2 is the approved delivery source for the release roadmap: R1 GMT + Foundational Resilience on February 26, 2027; R2 Wire + Distributed Resilience on March 31, 2027; R3 Enterprise + Cyber Resilience on April 29, 2027; and G4 Program Closure on April 30, 2027.

The approved source artifacts contain 278 WBS records and 1,119 traceability records. Their 34 roll-up rows are retained but excluded from detailed effort calculations to avoid double-counting; the reconciled detailed delivery effort is 685.5 hours. The December 27 historical control is 56.066667 hours of WBS actual effort, 25.5 hours of non-WBS actual effort and 81.566667 hours total. The V2 source detailed actual fields total 56.5 hours; the +0.433333-hour reconciliation delta is disclosed, not silently substituted. This is a schedule model, not confirmation of available owner capacity.

The registered V1 funding baseline is CAD 233,000. Applying its modeled blended rate to the detailed V2 effort indicates CAD 274,932, leaving an indicative CAD 41,932 funding gap. No incremental capacity or funding is assumed. The gap remains escalated for Program Owner approval; under DEC-039, this open exposure does not change the formally approved overall GREEN health or imply risk acceptance.

Engineering completion, including component or release work-package completion, is not formal requirement acceptance. Formal acceptance requires the applicable release evidence, cumulative regression, mandatory security controls, financial reconciliation, UAT/OAT, production validation, cleanup and operational handover at the release G3/G4 gates.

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

## Baseline V2 — Financial and feasibility reconciliation

### Simulation financial model

The simulation financial model is hypothetical and effort-based.
It is not actual payroll, procurement expenditure, enterprise
implementation cost or realized business benefit.

The historical V1 modeled delivery budget of CAD 233,000
and 581-hour baseline establish the retained hourly rate.

Modeled hourly rate = 233,000 / 581.

The rate is retained at full calculation precision; displayed
financial values are rounded to cents.

### Approved financial position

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

The V2 contingency reserve is 20% of the forecast base cost
at approval, rounded to cents. It is not automatically drawn
when forecast effort changes.

The modeled baseline delivery cost and approved funding
envelope are distinct financial measures.

### Calculation methodology

| Measure | Formula |
|---|---|
| Modeled consumption | Recorded actual hours × historical hourly rate |
| Remaining cost | Remaining approved hours × historical hourly rate |
| Forecast base cost | Modeled consumption + remaining cost |
| Baseline cost | Approved baseline hours × historical hourly rate |
| Forecast saving | Baseline cost − forecast base cost |
| Approved funding | Forecast base cost at approval + approved reserve |
| Reserve available | Approved reserve − explicitly authorized utilization |

### Enterprise reference benefits

Enterprise reference benefits are illustrative and separate
from simulation economics. They are not realized savings.

The original hypothetical annual benefit categories are
retained except for the separately modeled CAD 30,000
cybersecurity benefit, which is excluded from the V2 benefit
total. Cybersecurity scope and mandatory controls are retained.

| Annual enterprise reference benefit | CAD |
|---|---:|
| Retained transaction revenue | 4,680 |
| Incident response efficiency | 60,000 |
| SLA penalty avoidance | 24,000 |
| Customer compensation avoidance | 22,500 |
| Investigation and reconciliation efficiency | 22,320 |
| Total hypothetical annual gross benefit | 133,500 |

| Release | Illustrative incremental annual gross benefit |
|---|---:|
| R1 | 57,000 |
| R2 | 45,411 |
| R3 | 31,089 |
| Total | 133,500 |

Release benefit allocations are illustrative, not validated
benefit commitments. Benefits accrue only after the applicable
capabilities are released and adopted.

Benefit calculations must distinguish prevented revenue loss,
cash avoidance and released operational capacity. Transaction
principal is not treated as lost revenue.

Enterprise investment, operating costs, adoption assumptions,
partial-year benefit realization and the evaluation horizon
must be independently established before an enterprise ROI
or payback conclusion is accepted.

### Simulation operating feasibility

Existing local hardware, Docker and open-source components
remain the simulation delivery basis. No additional mandatory
hosting or licensing purchase has been identified.

Incremental electricity and other operating costs are not
quantified. Illustrative maintenance of two hours per month
is an unvalidated operating assumption, not approved scope.

The optimistic weekday capacity scenario provides 712 gross
hours against 596.5 remaining hours. Gross headroom of 115.5
hours does not establish release feasibility.

The cumulative capacity shortfall through February is 80.5
hours under that scenario. Holidays, future non-WBS effort,
unresolved HOLDs and transition feasibility limit the result.

No additional working hours or revised release dates have
been authorized.

Earlier single-release, standalone Warranty and superseded
financial estimates are historical reference material and
must not be used as the active V2 financial baseline.
