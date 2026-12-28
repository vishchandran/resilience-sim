# PLN-002 — Requirements Specification

<!-- BASELINE-V2-PRECEDENCE -->
> **Baseline V2 — Active delivery baseline.** See [Baseline V2 — Release applicability and acceptance](#baseline-v2--release-applicability-and-acceptance). The approved V2 amendment takes precedence over superseded V1 dates, financial estimates, single-release sequencing and standalone Warranty or G5/G6 provisions. Original mandatory requirements, technical controls and historical approval records remain retained. Integrated publication acceptance is pending.


| Document control | Value |
|---|---|
| Program | Enterprise Resilience Simulation Program |
| Phase | 02 — Planning |
| Version | 1.3 |
| Date | 2026-12-13 |
| Owner / approver | Program Owner |
| Status | Approved by Program Owner on 2026-12-13; engineering validation and G2 traceability pending |
| Authorization boundary | Requirements publication only; Execution requires separate G2 authorization |
| Source | [02 — Planning](https://chatgpt.com/c/6b184b7d-0618-83ea-ae95-5d4deb7fddbf), complete 50-turn accessible history |
| Upstream baseline | [INI-001](../01-initiation/INI-001-program-charter.md) and [INI-002](../01-initiation/INI-002-opportunity-feasibility-assessment.md) |

This independently developed personal simulation uses synthetic customer and financial data. Business-case figures are hypothetical; approved engineering targets are obligations to validate, not measured capabilities or banking industry standards. Illustrative visuals are not runtime evidence.

## 1. Business context, purpose and objectives

### 1.1 Business problem

Financial institutions rely on interconnected applications, infrastructure and external payment networks. Failures can cause transaction delays, uncertain outcomes, financial exposure and operational intervention. Technical restoration alone does not establish business recovery or financial integrity.

### 1.2 Proposed solution

A simulated GMT and Wire banking ecosystem integrated with an Enterprise Resilience Command Centre demonstrates proactive detection, controlled recovery, transaction impact assessment, financial integrity and independent technical and business recovery. Controlled experiments validate these capabilities before steady-state Warranty.

### 1.3 Purpose and business objectives

Define the approved V1 requirements for a functional Customer Banking Simulator and the Enterprise Resilience Command Centre, the program's primary product. Demonstrate actual transaction processing, runtime failures, telemetry, intervention and recovery against simulated payment dependencies.

| Objective | Required outcome | Principal requirement / acceptance coverage |
|---|---|---|
| BO01 | Business service continuity through failure isolation and protection | FR-C01–08; FR-T01–10; NFR-AV01–25; NFR-SC01–10; RS01–07; AC01–05 |
| BO02 | Proactive detection and timely intervention to reduce impact | FR-CC01–09; FR-O01–14; NFR-OB01–21; AC07–09 |
| BO03 | Transaction integrity, controlled recovery and reconciliation | BI-01–08; FR-R01–07; FR-RA01–18; NFR-DI01–12; RS08; AC06, AC14 |
| BO04 | Correlated business and technical observability | FR-E01–16; FR-T01–10; FR-O01–14; NFR-AV01–25; AC08–09 |
| BO05 | Independent technical and business recovery assurance | FR-RA01–18; NFR-RC01–10; AC05–07, AC13 |
| BO06 | Controlled experiments and evidence-based validation | FR-TM01–14; FR-RE01–16; RS01–08; AC03, AC12–14 |

This is a coverage map, not a completed requirements-to-test matrix. PLN-004 and GOV-001 must provide individual requirement, test and evidence links.

Trusted banking operations and continuous cybersecurity assurance extend BO01–06; see Section 7.9.

## 2. Scope and exclusions

### 2.1 Mandatory V1 scope

- International Payments only: Global Money Transfer (GMT) and International Wire.
- Two identifiable experiences: Customer Banking Simulator and unified six-module Command Centre.
- Preconfigured synthetic customers and accounts; persistent transactions and actual balance updates.
- Shared account validation, FX, fraud/compliance screening, funds reservation and transaction management, with product-specific rules.
- Synthetic external networks with real backend interactions and independently controllable failures.
- All eight resilience scenarios, all approved functional requirements, eight NFR categories and acceptance criteria.
- Automated resilience and recovery complemented by authorized human operational intervention.
- Local-first Docker Compose execution with GitHub version control, reproducible setup and controlled deployment.

The Banking Transaction, Observability and Operational Control planes remain active through Warranty. The Simulation and Testing plane is temporary: remove workload and fault-injection runtime after authorized production validation and before Warranty; retain source, configuration and historical evidence. GMT and Wire network simulators remain permanent functional dependencies.

Cybersecurity scope includes prevention, detection, containment, trusted recovery, posture visibility and supply chain assurance, with ten additional scenarios.

### 2.2 Exclusions and boundaries

No live banking systems, real customer data, actual external payment network or correspondent-bank connectivity, actual SWIFT messaging implementation, regulatory certification, actual geographically distributed disaster recovery, unrelated banking lines of business or mandatory cloud infrastructure. Kubernetes orchestration, automatic database sharding and AI predictive scaling are excluded from V1.

Customer registration, account opening, password recovery and beneficiary management are excluded. Fraud remains a simplified rules-based dependency: no machine-learning fraud engine, complex fraud scoring or full fraud investigation platform. Recovery excludes full enterprise case management, multi-level approval hierarchies, direct balance adjustments and mandatory-screening bypass. A lightweight production change registry is required, not a full ITSM platform.

Security excludes MFA, enterprise identity-provider integration, full privileged access management and enterprise SIEM integration. These exclusions do not remove the mandatory authentication, authorization, TLS, secrets, audit and scanning requirements.

Impacted payment value is not financial loss. Runtime reporting must not invent revenue-loss estimates. The initiation business case and financial impact assessment remain in scope for PLN-001; the Step 1 recommendation to omit runtime estimated revenue loss without a defensible model does not cancel that charter commitment.

## 3. Customer Banking Simulator

| ID | Requirement | Priority |
|---|---|---|
| FR-C01 | Customer login and logout | Must have |
| FR-C02 | View accounts and balances | Must have |
| FR-C03 | Initiate Global Money Transfer | Must have |
| FR-C04 | Initiate International Wire Payment | Must have |
| FR-C05 | Payment validation and confirmation | Must have |
| FR-C06 | View transaction status | Must have |
| FR-C07 | View transaction history | Must have |
| FR-C08 | Customer-visible failure, degradation and recovery | Must have |

Provide Accounts, Payments and History sections, meaningful payment validation and customer-visible successful, pending, rejected and failed outcomes. Show disruption and recovery accurately without treating an uncertain payment as a confirmed failure.

## 4. Payment journeys and business rules

### 4.1 Distinct payment journeys

| Capability | GMT | International Wire |
|---|---|---|
| Customer / source currency | Retail / CAD | Retail / CAD |
| Intended simulator use | Everyday international transfer | Higher-value international transfer |
| Recipient information | Simplified bank details | Detailed bank and SWIFT/BIC details |
| Destination / FX | Foreign currency; FX required | Foreign currency; FX for cross-currency transfer |
| Processing | Near-real-time simulation | Asynchronous processing |
| Acknowledgement | Completed or pending | Accepted for processing, not final settlement |
| Downstream | Simulated GMT network | Simulated Wire network |
| Screening | Applicable mandatory controls and product-specific risk policy | Applicable mandatory controls and product-specific risk policy |
| Tracking | Persistent status and history | Persistent status and history |

Both journeys obtain recipient/amount and FX quote (and Wire fees), allow review and confirmation, validate account/payment and perform a preliminary funds check. Compliance precedes fraud screening; after approval, atomically recheck and reserve funds. Post customer debit and clearing credit and consume the reservation atomically; establish durable submission intent before external submission. GMT normally completes synchronously or returns pending where eligible; Wire returns Bank ACK after durable acceptance and processes asynchronously. Network ACK confirms external receipt, not settlement. Completion requires confirmed external success and internal settlement accounting. FX is synthetic and configurable; no live-market integration is implied.

![GMT journey: logical business sequence, not deployment architecture.](assets/gmt-payment-journey.svg)

![Wire journey: acknowledgement is distinct from asynchronous completion.](assets/wire-payment-journey.svg)

### 4.2 Transaction lifecycle

| Status | Meaning |
|---|---|
| Initiated | Request received |
| Validating | Account/payment checks, preliminary funds check and quote validation |
| Screening | Applicable compliance followed by fraud checks |
| Under Review | Conditional screening investigation |
| Funds Reserved | Atomic funds recheck and reservation after screening |
| Accepted | Durable internal financial commitment and processing intent; Bank ACK eligible |
| Processing | External submission or subsequent processing |
| Pending | Conditional waiting, uncertainty or recovery |
| Completed | Confirmed external success and completed internal settlement accounting |
| Rejected | Business or screening rejection before financial commitment |
| Failed | Confirmed unsuccessful outcome and required financial remediation completed |

Pending reasons distinguish scheduled submission/settlement windows from downstream unavailability, scheduled retry, unknown outcome, reconciliation and manual intervention. Reconciliation is an activity, not a customer status. Pending and Under Review are optional branches. Network ACK is distinct from Bank ACK and settlement confirmation. See PLN-003 for transition guards.

![Transaction lifecycle with optional pending and review branches.](assets/transaction-lifecycle.svg)

### 4.3 Business invariants

| ID | Requirement |
|---|---|
| BI-01 | A payment must not cause an unintended duplicate debit. |
| BI-02 | Available balance must not become negative. |
| BI-03 | No payment may bypass its applicable mandatory screening controls. Enhanced screening must be triggered based on individual transaction risk and aggregate customer activity. |
| BI-04 | A payment must not be marked completed before confirmed external success and internal settlement accounting. |
| BI-05 | An uncertain downstream outcome must remain unresolved until verified; no premature failure, duplicate submission or compensation. |
| BI-06 | Following a confirmed unsuccessful payment, release any unconsumed reservation or post an appropriate compensating credit where funds have already been debited. Uncertain outcomes must not trigger automatic release or compensation. |
| BI-07 | Recovery must preserve transaction, ledger, clearing, reservation and account consistency and verify authoritative outcomes. |
| BI-08 | Every financial state change must be auditable. |

### 4.4 Product screening and customer risk

| ID | Requirement |
|---|---|
| FR-R01 | GMT and Wire shall maintain independent screening thresholds and risk assessment rules. |
| FR-R02 | Low-value payments may qualify for simplified screening, subject to mandatory controls. |
| FR-R03 | Each product shall independently monitor transaction velocity and cumulative payment values. |
| FR-R04 | Repeated low-value payments shall trigger enhanced screening when configured thresholds are breached. |
| FR-R05 | A consolidated customer risk profile shall maintain transaction, screening and flagging history across both products. |
| FR-R06 | An elevated customer risk status originating from either product shall trigger enhanced screening across both products. |
| FR-R07 | All screening decisions and risk status changes shall be auditable. |

Basic fraud assessment, sanctions controls and transaction velocity monitoring apply to all transactions; enhanced fraud/AML screening is risk-based. Simplified screening never removes applicable mandatory controls. Product thresholds, velocity and cumulative-value assessments are independent; transaction/screening/flag history and elevated customer risk are consolidated across GMT and Wire to prevent cross-product circumvention.

Illustrative thresholds in the discussion ($500, five payments in ten minutes, $2,000 per day) are **not approved values**. Risk-flag expiry, failure-handling detail, concurrency controls and physical screening service boundaries remain open. The approved non-bypass invariant governs degraded operation.

![Independent product screening with consolidated customer risk.](assets/customer-risk-screening.svg)

### 4.5 Funds reservation, financial outcomes and retries

| Stage | Financial action |
|---|---|
| Validation and screening | Preliminary funds check; no debit or reservation |
| Screening approved | Atomic funds recheck and reservation |
| Financial commitment | Atomic customer debit, clearing credit and reservation consumption |
| Before external submission | Persist durable submission intent with stable reference |
| Confirmed external success | Complete internal settlement accounting; then mark Completed |
| Confirmed unsuccessful before debit | Release unconsumed reservation |
| Confirmed unsuccessful after debit | Idempotent compensating credit and clearing reversal |
| Unknown outcome | Retain committed debit; verify and reconcile before further action |
| Prolonged uncertainty | Escalate for authorized investigation |

Book balance is posted balance; available balance excludes unconsumed reservations. Illustrative CAD 5,000 balance and CAD 1,000 payment: after reservation book 5,000 / available 4,000 / reserved 1,000; after debit book 4,000 / available 4,000 / reserved 0. Unknown outcome retains the debit. Confirmed unsuccessful outcome after compensation restores 5,000. No duplicate debit, lost accepted payment or unexplained discrepancy is permitted.

![Funds management with illustrative CAD values.](assets/funds-management.svg)

| Failure boundary | Required recovery behavior |
|---|---|
| Screening unavailable | Hold and controlled retry; never bypass |
| FX timeout | Controlled retry with quote-expiry validation |
| Reservation or debit response lost | Verify authoritative state before retry or submission |
| Committed debit not submitted | Recover durable intent using stable reference |
| External response lost | Verify outcome before any resubmission |
| External success; accounting incomplete | Recover accounting only; never resend payment |
| Confirmed unsuccessful | Release reservation or compensate as appropriate |
| Wire processing failure | Controlled, idempotent message reprocessing with duplicate prevention |
| Business rejection | No automatic retry |
| Exhausted retry budget / unresolved outcome | Hold and escalate; no premature failure |

Customer retries reuse the same idempotency key. Gateway does not independently resend payments. Product owns synchronous retries; consumer owns asynchronous retries; ledger deduplicates financial operations. One retry owner per operation, bounded attempts and deadlines, exponential backoff with jitter and observable outcomes prevent nested amplification. Reconciliation uses authoritative product, ledger and network interfaces, triggered by events, schedules, end-cycle, on-demand or post-recovery checks. Owning services perform recovery; no direct balance adjustment. Exact retry parameters remain subject to engineering validation.

## 5. Enterprise Resilience Command Centre

### 5.1 Unified dashboard and common behavior

All six modules appear on one desktop screen as three columns by two rows. Each tile exposes live summary indicators and expands into an operational workspace. Shared filters cover payment product, time and experiment; active experiment status persists, critical alerts remain visible, and users can return to the dashboard or switch modules.

| Module | Responsibility |
|---|---|
| Executive Overview | Business health, impact, availability, error budgets and recovery summary |
| Service Topology | Component health, dependencies and failure propagation |
| Observability | Metrics, logs, traces and prioritized alerts |
| Traffic Management | Demand generation and capacity management |
| Resilience Experiments | Controlled runtime failure injection |
| Recovery & Assurance | Recovery validation, reconciliation and manual Ops intervention |

| ID | Requirement |
|---|---|
| FR-CC01 | Display a dynamic severity indicator on each functional tile. |
| FR-CC02 | Display the reason why a functional domain requires attention. |
| FR-CC03 | Display a consolidated count of domains by severity. |
| FR-CC04 | Allow users to filter domains requiring attention. |
| FR-CC05 | Enable direct navigation from an alert to the relevant operational workspace. |
| FR-CC06 | Automatically reassess severity as system conditions change. |
| FR-CC07 | Distinguish unavailable telemetry from healthy system behavior. |
| FR-CC08 | Retain outstanding business recovery alerts after technical recovery. |
| FR-CC09 | Correlate related alerts to the originating incident or experiment. |

| Indicator | Meaning |
|---|---|
| Red — Urgent | Immediate intervention required |
| Amber — Warning | Degradation or emerging risk |
| Green — Normal | Within agreed thresholds |
| Grey — Unknown | Insufficient/unavailable telemetry; never assume healthy |

Correlate multiple domain alerts to their originating incident/experiment; do not count each tile as a separate incident. Exact severity and escalation rules remain configurable architecture decisions.

![Approved six-tile desktop arrangement; conceptual layout, no live telemetry.](assets/command-centre-layout.svg)

![Modular detail of Command Centre tile behavior and shared context.](assets/command-centre-tile.svg)

During Warranty all six modules remain accessible. Traffic Management retains live monitoring and operational traffic controls plus read-only workload history; Resilience Experiments retains read-only historical evidence. Synthetic workload generation and failure injection are disabled and their runtime and execution permissions removed. Other permanent capabilities remain operational.

### 5.2 Executive Overview

| ID | Requirement |
|---|---|
| FR-E01 | Display independent GMT and Wire business service health. |
| FR-E02 | Display business service availability against agreed targets. |
| FR-E03 | Display transaction volumes and outcome distribution. |
| FR-E04 | Distinguish business rejections from technical failures. |
| FR-E05 | Display the number and monetary value of impacted payments. |
| FR-E06 | Display active disruptions and affected business services. |
| FR-E07 | Display availability and transaction outcome trends. |
| FR-E08 | Display recovery status against agreed recovery objectives. |
| FR-E09 | Support filtering by payment product, time range and experiment. |
| FR-E10 | Display technical and business recovery status independently. |
| FR-E11 | Display automated recovery progress and outstanding impacted transactions. |
| FR-E12 | Display transactions requiring manual operational review. |
| FR-E13 | Display reconciliation backlog and unresolved transaction outcomes. |
| FR-E14 | Display outstanding operational actions and their ageing. |
| FR-E15 | Display recovery completion against agreed technical and business recovery objectives. |
| FR-E16 | Display post-recovery transaction and financial integrity validation status. |

Distinguish legitimate business rejections from technical failures and impacted payment value from loss. Show independently technical restoration, business recovery, outstanding payments, reconciliation and manual Ops review. Executive Overview summarizes; Recovery & Assurance performs controlled intervention.

### 5.3 Service Topology

| ID | Requirement |
|---|---|
| FR-T01 | Visualize application, domain and infrastructure layers. |
| FR-T02 | Display component-level health indicators. |
| FR-T03 | Visualize service dependencies and communication paths. |
| FR-T04 | Highlight the originating failure component where identifiable. |
| FR-T05 | Highlight observed failure propagation across dependencies. |
| FR-T06 | Identify impacted and unaffected business services. |
| FR-T07 | Allow users to select individual components for detailed investigation. |
| FR-T08 | Display component recovery status. |
| FR-T09 | Correlate topology changes with active resilience experiments. |
| FR-T10 | Distinguish logical components from physical runtime instances. |

A predefined logical topology with dynamic actual telemetry supports investigation without requiring automated discovery. The illustration below expresses business dependencies only; service counts, physical containers and deployment boundaries are not approved.

![Logical shared and product-specific dependencies, not a physical architecture.](assets/service-topology.svg)

### 5.4 Observability

| ID | Requirement |
|---|---|
| FR-O01 | Display request throughput, latency (P50/P95/P99) and technical error rates. |
| FR-O02 | Display CPU, memory, connection pool and infrastructure saturation metrics. |
| FR-O03 | Display database health, replication lag and connection utilization. |
| FR-O04 | Display messaging queue depth, consumer lag and processing rates. |
| FR-O05 | Display retry, timeout, circuit breaker and rate-limiting activity. |
| FR-O06 | Capture and display structured application and infrastructure logs. |
| FR-O07 | Capture end-to-end distributed transaction traces. |
| FR-O08 | Correlate metrics, logs and traces using transaction, trace and experiment identifiers where applicable. |
| FR-O09 | Display threshold breaches, alert severity and affected components. |
| FR-O10 | Support filtering by service, transaction, time range and experiment. |
| FR-O11 | Display historical telemetry before, during and after failure injection. |
| FR-O12 | Detect missing or stale telemetry. |
| FR-O13 | Prevent sensitive customer information from appearing in telemetry. |
| FR-O14 | Provide navigation to detailed Grafana dashboards. |

Use a custom resilience experience integrated with established technical observability tools, including required navigation to Grafana. Detailed tool combinations, collection paths and deployment remain subject to PLN-003. Operational metrics must come from actual behavior, not dashboard sample data.

### 5.5 Traffic Management

| ID | Requirement |
|---|---|
| FR-TM01 | Generate synthetic payment requests against actual application APIs. |
| FR-TM02 | Start and stop workload generation from the Command Centre. |
| FR-TM03 | Configure target transaction throughput. |
| FR-TM04 | Configure independent GMT and Wire traffic distribution. |
| FR-TM05 | Support steady, ramp-up, surge and intermittent burst traffic patterns. |
| FR-TM06 | Configure workload duration. |
| FR-TM07 | Generate transactions using synthetic customer and account data. |
| FR-TM08 | Display target, attempted, admitted and completed transaction throughput independently. |
| FR-TM09 | Display rate limiting, throttling, load shedding and backpressure activity. |
| FR-TM10 | Allow workload generation to continue during failure injection and recovery. |
| FR-TM11 | Enforce configurable workload safety limits and emergency termination. |
| FR-TM12 | Retain workload configuration and execution history for repeatable experiments. |
| FR-TM13 | Correlate workload execution with resilience experiments and recovery evidence. |
| FR-TM14 | Highlight capacity breaches and conditions requiring urgent attention. |

Generated and customer-initiated requests use the same application entry point, authentication, validation and business controls. No direct database insertion or bypass is permitted. Display target, attempted, admitted and completed throughput separately; prototype sliders and example throughput are not capacity commitments. Scaling additionally follows §7.5.

### 5.6 Resilience Experiments

| ID | Requirement |
|---|---|
| FR-RE01 | Provide a catalog of supported resilience experiments. |
| FR-RE02 | Configure target component, failure type, intensity and duration. |
| FR-RE03 | Perform pre-experiment health and safety checks. |
| FR-RE04 | Require explicit operator authorization before failure injection. |
| FR-RE05 | Inject actual controlled runtime failures. |
| FR-RE06 | Display active experiment status and elapsed duration. |
| FR-RE07 | Support immediate manual termination of failure injection. |
| FR-RE08 | Automatically terminate injection at its configured time limit. |
| FR-RE09 | Capture baseline, disruption and recovery telemetry. |
| FR-RE10 | Correlate experiments with impacted business services and transactions. |
| FR-RE11 | Record experiment configuration, operator actions and outcomes. |
| FR-RE12 | Support repeatable execution of previously configured experiments. |
| FR-RE13 | Compare expected resilience behavior against observed behavior. |
| FR-RE14 | Highlight uncontrolled failures and safety threshold breaches as urgent. |
| FR-RE15 | Restrict failure injection to explicitly authorized simulation components. |
| FR-RE16 | Initiate recovery validation following failure termination. |

Exactly one active failure experiment at a time; concurrent payment workload is allowed. Require prechecks, operator authorization, target allowlist, maximum duration, emergency stop, automatic termination and an audit trail. The controller stays outside the payment path and must not receive unrestricted Docker-host access.

Ending injection does not establish recovery or permit automatic incident closure without validation. Actual failure mechanisms must affect authorized simulation components and produce measured behavior.

![Independent workload and experiment controls with recovery validation.](assets/workload-and-experiments.svg)

### 5.7 Recovery & Assurance

| ID | Requirement |
|---|---|
| FR-RA01 | Measure technical and business recovery independently. |
| FR-RA02 | Measure actual recovery times against agreed recovery objectives. |
| FR-RA03 | Validate recovery point objectives where applicable. |
| FR-RA04 | Track automatically recovered and outstanding impacted transactions. |
| FR-RA05 | Support controlled automated retries and recovery processing. |
| FR-RA06 | Reconcile internal transaction records with downstream payment outcomes. |
| FR-RA07 | Validate funds reservations, debits, clearing, settlement accounting, compensation and account balances. |
| FR-RA08 | Detect duplicate debits, lost transactions and unexplained financial discrepancies. |
| FR-RA09 | Provide a manual Ops review queue with exception reasons and ageing. |
| FR-RA10 | Provide transaction-level investigation and correlated telemetry. |
| FR-RA11 | Support controlled manual retries and reconciliation. |
| FR-RA12 | Record operator investigation notes and resolution evidence. |
| FR-RA13 | Maintain an audit trail of automated and manual recovery actions. |
| FR-RA14 | Prevent unauthorized financial adjustments and screening bypass. |
| FR-RA15 | Validate experiment-specific recovery acceptance criteria. |
| FR-RA16 | Prevent incident closure until mandatory recovery checks are satisfied. |
| FR-RA17 | Retain recovery evidence and experiment results. |
| FR-RA18 | Highlight unresolved recovery exceptions requiring urgent attention. |

| Milestone | Completion rule |
|---|---|
| Technical recovery | Affected services restored within agreed health thresholds |
| Business recovery | Processing restored and impacted transactions verified to acceptable outcomes |
| Incident closure | Outstanding actions resolved, mandatory integrity checks passed and evidence recorded |

The milestones can overlap and must be measured independently. RPO is independently validated where applicable.

| Condition | Recovery response |
|---|---|
| Temporary dependency failure | Controlled automated retry |
| Application crash | Automated traffic redistribution |
| Backlog | Consumer recovery |
| Unknown downstream outcome | Reconciliation before resubmission |
| Retry exhaustion | Manual Ops review |
| Screening exception | Authorized review without mandatory-control bypass |
| Financial discrepancy | Investigation and controlled resolution |
| Duplicate detected | Prevent duplicate posting and investigate |

Manual Ops supports exception reasons/ageing, transaction and retry history, correlated telemetry, controlled eligible retry/reconciliation, notes, evidence-based resolution and audit. All actions call authorized backend services enforcing normal business rules; the UI cannot directly manipulate financial records.

![Independent recovery milestones and evidence-based closure.](assets/recovery-assurance.svg)

Incident closure requires technical and business recovery, all impacted transactions accounted for, verified financial integrity, resolved outstanding actions, recorded RTO/RPO and retained evidence. Record objective breaches even when eventual closure is achieved. Measure restoration of redundancy separately.

## 6. Resilience scenarios

All eight are mandatory V1 (P0). The proposed optional/feasibility-based treatment of RS05 and RS07 was explicitly rejected by the instruction to retain all eight.

| ID | Scenario | Runtime disruption / required capability |
|---|---|---|
| RS01 | Downstream unavailability | Block a dependency; circuit breaker, graceful degradation and isolation |
| RS02 | Downstream latency | Add latency; timeouts, controlled retries and circuit breaker |
| RS03 | Traffic surge | Increase actual API workload; rate limiting, load shedding and backpressure |
| RS04 | Application instance failure | Terminate an instance; health checks, redundancy and load balancing |
| RS05 | Database failure and failover | Stop/isolate primary; validate replication, fence former primary, promote eligible replica, verify integrity and restore redundancy |
| RS06 | Messaging backlog | Suspend consumer; queue management, backpressure and recovery |
| RS07 | Simulated regional outage | Isolate logical regional services; validate standby readiness, fence former writers, safely migrate traffic, measure RTO/RPO and restore redundancy |
| RS08 | Partial transaction failure | Lose response after downstream acceptance; idempotency and reconciliation |

For every scenario record business objective, baseline, injection, detection, resilience response, customer/transaction/financial impact, technical recovery, business recovery, manual intervention and acceptance evidence. Detailed test procedures belong in PLN-004; technology and parameters in PLN-003. RS07 is logical isolation on local infrastructure, not geographic disaster recovery.

### Cyber resilience scenarios (additional to RS01–08)

| ID | Mandatory requirement |
|---|---|
| CYB-01 | Credential abuse: detect and throttle. |
| CYB-02 | Compromised customer session: restrict and revoke. |
| CYB-03 | Compromised application service: prevent lateral movement and isolate. |
| CYB-04 | Compromised service credentials: revoke and restore trust. |
| CYB-05 | Untrusted dependency or artifact: block deployment. |
| CYB-06 | Unauthorized configuration: reject or detect and remediate drift. |
| CYB-07 | Payment API abuse: prevent unauthorized financial transactions. |
| CYB-08 | Unauthorized privileged recovery: deny and audit. |
| CYB-09 | Security monitoring disruption: unknown posture and restrict unsafe recovery. |
| CYB-10 | Destructive data incident: contain, preserve evidence and validate integrity. |
| CYB-11 | CI/CD and deployment identity compromise: detect unauthorized workflow or deployment activity using isolated synthetic credentials; independently suspend deployment, revoke affected credentials, preserve audit evidence, assess artifacts and both logical regions, restore trusted deployment capability and independently verify security, technical, business and financial integrity before authorized resumption. |

![Integrated validation scope. Conceptual, not runtime evidence.](assets/cyber-validation.svg)

Three valid formal executions per cyber scenario; 33 additional executions, 57 combined minimum (19 scenarios: 8 operational and 11 cyber), excluding dry runs, invalid runs, retests and specialist assessments.

## 7. Non-functional requirements

### 7.1 Performance

No performance requirement IDs were assigned in Step 1; preserve these targets without inventing an approved ID series.

| Workload / metric | Approved target |
|---|---|
| Normal sustained workload | 100 TPS |
| Peak workload | 250 TPS |
| Stress workload | 500 TPS |
| Technical error rate at normal load | ≤ 0.1% |
| Command Centre refresh | ≤ 5 seconds |

| Operation | P95 | P99 |
|---|---|---|
| Balance inquiry | ≤ 50 ms | ≤ 100 ms |
| Transaction status inquiry | ≤ 50 ms | ≤ 100 ms |
| Paginated transaction history | ≤ 100 ms | ≤ 200 ms |
| GMT processing | ≤ 1,000 ms | ≤ 2,000 ms |
| Wire submission acknowledgement | ≤ 500 ms | ≤ 1,000 ms |

Measure the complete server request path, including authentication, authorization and retrieval, at normal sustained load. Exclude browser rendering and external network latency. Define workload mix and test durations in PLN-004; benchmark the full concurrent local stack. Wire acknowledgement is not settlement. Stress workload is a test demand, not a promise of 500 successful completions per second. Do not trade balance accuracy or consistency for latency; caching requires evidence.

### 7.2 Availability and error budgets

| ID | Requirement |
|---|---|
| NFR-AV01 | Measure business and technical availability independently. |
| NFR-AV02 | Measure GMT and Wire availability independently. |
| NFR-AV03 | Prevent a product-specific failure from unnecessarily disrupting other business services. |
| NFR-AV04 | Eliminate single points of failure within the mandatory resilience scenario boundaries. |
| NFR-AV05 | Ensure observability or Command Centre failures do not interrupt banking services. |
| NFR-AV06 | Distinguish available, degraded, unavailable and unknown service states. |
| NFR-AV07 | Record availability breaches, disruption duration and business impact. |
| NFR-AV08 | Maintain separate availability measurements for normal operations and controlled resilience experiments. |
| NFR-AV09 | Maintain independent error budgets for each business service. |
| NFR-AV10 | Support monthly and annual error budget views. |
| NFR-AV11 | Display allocated, consumed and remaining error budgets. |
| NFR-AV12 | Track error budget burn rate and projected exhaustion. |
| NFR-AV13 | Generate proactive alerts for excessive consumption and burn rates. |
| NFR-AV14 | Correlate budget consumption with originating incidents and failures. |
| NFR-AV15 | Maintain historical availability and error budget consumption records. |
| NFR-AV16 | Distinguish operational downtime from controlled experiment downtime. |
| NFR-AV17 | Support both time-based and request-based availability measurements. |
| NFR-AV18 | Classify downtime by originating cause. |
| NFR-AV19 | Maintain separate planned and unplanned downtime records. |
| NFR-AV20 | Correlate change-induced disruptions with production change records. |
| NFR-AV21 | Track approved maintenance windows and downtime overruns. |
| NFR-AV22 | Support configurable error budget inclusion and exclusion policies. |
| NFR-AV23 | Report gross customer-facing availability and policy-adjusted SLO availability independently. |
| NFR-AV24 | Track change failure rate and change-induced business impact. |
| NFR-AV25 | Prevent unauthorized or unaudited downtime reclassification. |

| Service | SLO design objective | 30-day budget | 365-day budget |
|---|---|---|---|
| Balance inquiry | 99.99% | 4.32 min | 52.56 min |
| Transaction inquiry | 99.99% | 4.32 min | 52.56 min |
| GMT | 99.95% | 21.60 min | 262.80 min (4.38 h) |
| International Wire | 99.95% | 21.60 min | 262.80 min (4.38 h) |
| Command Centre | 99.9% | 43.20 min | 525.60 min (8.76 h) |

Time budget = eligible reporting duration × (1 − SLO). The examples assume continuous 30/365-day periods; calendar periods and eligible denominators must be explicit. Support request-based measurements too. Report actual observed coverage, unknown/unmonitored periods and simulated history separately. Short local runs cannot certify monthly/annual SLO attainment.

![Availability objectives and illustrative GMT monthly budget.](assets/availability-error-budget.svg)

| Budget consumed | Status / response |
|---|---|
| 0–49% | Normal operations |
| 50–79% | Warning; investigate trends |
| 80–99% | Critical; prioritize resilience remediation |
| ≥ 100% | Breached; review release restrictions and corrective action |

Burn-rate alerts operate independently of consumption thresholds. Show allocated, consumed, remaining budget, burn rate, projected exhaustion, historical trends and originating incidents in monthly/yearly views.

| Downtime category | Required treatment |
|---|---|
| Unplanned incident | Consumes operational budget |
| Change-induced failure / rollback / overrun | Consumes operational budget; correlate to change |
| Approved planned maintenance | Separate record; exclusion only under explicit SLO policy |
| Controlled experiment | Separate experiment reporting/budget; keep total impact visible |
| Unmonitored period | Unknown, never successful uptime |

A production change is not automatically planned downtime. Report gross customer-facing availability independently of policy-adjusted availability. Maintenance exclusion policy and overlapping-incident aggregation remain unresolved, not blanket approved exclusions.

The change registry captures ID, description, approved window, planned/actual/additional downtime, affected services and transactions, outcome and consumed budget. Track change failure rate; prevent unaudited reclassification.

![Downtime classification with policy boundaries made explicit.](assets/downtime-classification.svg)

### 7.3 Recoverability

| ID | Requirement |
|---|---|
| NFR-RC01 | Measure time to detect and contain failures. |
| NFR-RC02 | Measure technical and business recovery independently. |
| NFR-RC03 | Track recovery objective breaches by scenario. |
| NFR-RC04 | Prevent loss of acknowledged financial transactions. |
| NFR-RC05 | Prevent duplicate financial processing during recovery. |
| NFR-RC06 | Support automated recovery wherever safe and feasible. |
| NFR-RC07 | Escalate unresolved recovery exceptions to manual Ops review. |
| NFR-RC08 | Validate transaction and financial integrity after recovery. |
| NFR-RC09 | Retain measurable recovery evidence for every experiment. |
| NFR-RC10 | Track historical recovery performance and trends. |

| Scenario | Technical RTO | Business RTO |
|---|---|---|
| RS01 | 30 sec* | 2 min* |
| RS02 | 30 sec* | 2 min* |
| RS03 | 15 sec | 60 sec |
| RS04 | 10 sec | 30 sec |
| RS05 | 30 sec | 2 min |
| RS06 | 30 sec | 5 min |
| RS07 | 60 sec | 5 min |
| RS08 | 30 sec* | 5 min* |

*When recovery depends on an unavailable downstream, separately measure restoration after dependency recovery and total disruption duration. Detection and containment are measured from original disruption. Do not hide dependency downtime by resetting all clocks.*

| Data | RPO |
|---|---|
| Account balances and ledger | Zero |
| Accepted payments | Zero |
| Funds reservations | Zero |
| Fraud/compliance decisions | Zero |
| Durable payment messages | Zero |
| Recovery/operational audit | Zero |
| Metrics, logs and traces | ≤ 30 sec |

Zero RPO protects acknowledged durably committed records; it does not promise every in-flight request succeeds. These approved targets still require feasibility and execution evidence.

Technical RTO is the maximum acceptable time from disruption to validated restoration of required technical services. Business RTO is the maximum acceptable time from disruption to restored business capability, recovered impacted transactions and verified financial integrity. Actual recovery durations must be measured independently and compared against the approved RTO targets. RPO is the maximum acceptable data loss expressed in time. Time to Restore Redundancy (TTRR) measures restoration of required replication and standby protection independently of service recovery. PLN-004 must define exact clocks, stability windows and TTRR target; existing RTO/RPO targets remain unchanged.

Continuous standby readiness requires current replication, financial consistency, durable messaging, service/dependency health, capacity, security and external connectivity. Unknown readiness is not healthy. Detect and contain, validate readiness, fence former writers, promote eligible replicas, validate post-promotion readiness and route only eligible traffic. Automatic and manual failover use identical safety gates; pre-scale, throttle or selectively migrate where capacity is limited. Block unsafe writes when durability or fencing cannot be established. Acknowledgement requires applicable durable commitment. Failback is manual, authorized and subject to resynchronization and readiness; automatic failback is disabled. Measure technical recovery, business recovery and redundancy restoration separately. Logical regional failure on one host does not establish physical disaster recovery.

### 7.4 Data integrity

| ID | Requirement | Acceptance target |
|---|---|---|
| NFR-DI01 | Prevent duplicate financial debits | Zero |
| NFR-DI02 | Prevent loss of acknowledged payment transactions | Zero |
| NFR-DI03 | Prevent unauthorized negative available balances | Zero |
| NFR-DI04 | Prevent unexplained financial discrepancies | Zero |
| NFR-DI05 | Ensure idempotent payment processing and retries | 100% of applicable operations |
| NFR-DI06 | Maintain consistency between ledger, clearing, settlement, balance and funds reservations | 100% |
| NFR-DI07 | Reconcile internal and downstream payment outcomes | 100% accounted for before incident closure |
| NFR-DI08 | Prevent invalid transaction state transitions | Zero |
| NFR-DI09 | Prevent mandatory fraud and compliance screening bypass | Zero |
| NFR-DI10 | Maintain an auditable history of financial state changes | 100% |
| NFR-DI11 | Preserve committed financial records during failover | Zero data loss |
| NFR-DI12 | Prevent stale balance information from authorizing payments against unavailable funds | Zero |

Integrity takes precedence over availability: hold or reject unsafe processing. Unknown outcomes remain unresolved until verified; retain committed debit or any unconsumed reservation as appropriate. An unresolved payment is not necessarily an integrity violation, but it prevents claiming complete integrity assurance.

### 7.5 Scalability

| ID | Requirement |
|---|---|
| NFR-SC01 | Support horizontal scaling of stateless application services. |
| NFR-SC02 | Distribute incoming traffic across healthy application instances. |
| NFR-SC03 | Support adding and removing application instances without interrupting normal operations. |
| NFR-SC04 | Detect resource saturation and emerging capacity bottlenecks. |
| NFR-SC05 | Support rate limiting, load shedding and backpressure when capacity is exhausted. |
| NFR-SC06 | Support independent scaling of asynchronous message consumers. |
| NFR-SC07 | Maintain financial integrity during scaling operations. |
| NFR-SC08 | Measure throughput and latency before and after scaling. |
| NFR-SC09 | Support configurable resource and concurrency limits. |
| NFR-SC10 | Identify maximum sustainable throughput through performance testing. |

Automatic horizontal scale-out/scale-in and consumer scaling are primary. Retain manual instance adjustment and temporary suspension/resumption as an operational safeguard, using the same underlying mechanism. The earlier proposal that a manual interface was unnecessary was superseded by the final approval retaining both.

Require configurable thresholds, min/max counts, cooldowns, resource/concurrency limits, health validation and graceful draining. Show healthy/unhealthy/active instances, distribution, CPU/memory/pool use, triggers, time, counts changed, measured improvements, remaining capacity and bottlenecks. Audit automatic and manual actions. Backpressure and load shedding remain necessary when the database or host is saturated. Scaling does not add physical host capacity.

### 7.6 Security

| ID | Requirement |
|---|---|
| NFR-SE01 | Authenticate all customer and Command Centre users. |
| NFR-SE02 | Enforce role-based access control. |
| NFR-SE03 | Prevent customers from accessing other customers' accounts and transactions. |
| NFR-SE04 | Enforce authorization at the backend, not just the UI. |
| NFR-SE05 | Encrypt sensitive communications in transit. |
| NFR-SE06 | Protect stored credentials and sensitive configuration. |
| NFR-SE07 | Prevent secrets from being committed to GitHub. |
| NFR-SE08 | Use synthetic customer and financial data exclusively. |
| NFR-SE09 | Validate API inputs and protect against common application vulnerabilities. |
| NFR-SE10 | Protect privileged experiment, scaling and recovery endpoints. |
| NFR-SE11 | Maintain an audit trail of privileged operational actions. |
| NFR-SE12 | Prevent sensitive information from appearing in logs, metrics and traces. |
| NFR-SE13 | Enforce session expiry and secure logout. |
| NFR-SE14 | Restrict infrastructure and container management access. |
| NFR-SE15 | Perform dependency and vulnerability scanning. |
| NFR-SE16 | Prevent unauthorized modification of SLOs, error budgets and historical incident records. |
| NFR-SE17 | Restrict network access to internal services and databases. |
| NFR-SE18 | Enforce authentication and authorization during degraded operations and failover. |

| Capability | Customer | Observer | Operator | Administrator |
|---|---|---|---|---|
| Own accounts, payments and transactions | Yes | No | No | No |
| Command Centre / metrics / logs / traces | No | Yes | Yes | Yes |
| Generate traffic; run/stop experiments | No | No | Yes | Yes |
| Override scaling; authorized recovery | No | No | Yes | Yes |
| Configure SLOs/thresholds/security | No | No | No | Yes |
| Direct balance changes / screening bypass | No | No | No | No |

Authenticate all users and enforce authorization at the backend, including during degradation/failover. Mandatory V1 controls include session management, RBAC, TLS, secrets protection, audit logging and vulnerability scanning. Mechanisms and encryption boundaries are not finalized.

![Logical security responsibilities, not a finalized network or deployment design.](assets/security-boundaries.svg)

Existing valid sessions may continue during CIAM disruption only subject to token validity and security policy. Authenticate and authorize service-to-service communications; isolate ingress, banking, data, external integration and management boundaries. Secure GMT/Wire connectivity independently. Monitor certificate expiry, rotation and readiness. Administrator access does not automatically grant Operator permissions. Preserve mandatory financial, security and operational audit independently of telemetry. Revoke testing execution permissions at Warranty transition.

### 7.7 Alert-first observability

| ID | Requirement |
|---|---|
| NFR-OB01 | Collect real runtime metrics, logs and distributed traces. |
| NFR-OB02 | Instrument all critical payment processing components. |
| NFR-OB03 | Maintain end-to-end transaction trace correlation across synchronous and asynchronous processing. |
| NFR-OB04 | Meet agreed telemetry freshness targets. |
| NFR-OB05 | Detect missing, delayed or stale telemetry. |
| NFR-OB06 | Prevent telemetry collection failures from interrupting payment processing. |
| NFR-OB07 | Maintain bounded telemetry resource consumption. |
| NFR-OB08 | Enforce configurable retention and storage limits. |
| NFR-OB09 | Preserve historical incident and recovery evidence independently of raw telemetry retention. |
| NFR-OB10 | Support configurable alert thresholds and severity classifications. |
| NFR-OB11 | Synchronize component timestamps for reliable event correlation. |
| NFR-OB12 | Monitor the health of the observability platform itself. |
| NFR-OB13 | Prevent excessive metric cardinality and uncontrolled telemetry growth. |
| NFR-OB14 | Detect and report telemetry loss or incomplete transaction traces. |
| NFR-OB15 | Prioritize critical alert processing over routine telemetry processing. |
| NFR-OB16 | Support event-driven alerting for directly detectable critical failures. |
| NFR-OB17 | Push critical alerts to the Command Centre without waiting for periodic dashboard refresh. |
| NFR-OB18 | Support alert deduplication, correlation and suppression to prevent alert storms. |
| NFR-OB19 | Monitor alert delivery latency and alerting pipeline health. |
| NFR-OB20 | Protect critical alert processing during high-volume telemetry ingestion. |
| NFR-OB21 | Support alert acknowledgement, escalation and resolution tracking. |

| Metric | Approved target / priority |
|---|---|
| Directly detectable critical failure detection | ≤ 5 sec / P0 |
| Alert visibility after detection | ≤ 1 sec / P0 |
| Failure-to-alert visibility | ≤ 6 sec / P0 |
| Missing telemetry detection | ≤ 10 sec / P0 |
| Metrics collection interval | 5 sec / P1 |
| Dashboard refresh | ≤ 5 sec / P1 |
| Log ingestion latency P95 | ≤ 3 sec / P1 |
| Trace availability latency P95 | ≤ 5 sec / P1 |
| Payment transaction trace coverage | 100% |
| Instrumentation latency overhead P95 | ≤ 5 ms |

Processing priority P1 does not mean optional V1 scope. These targets supersede the earlier 10-second detection, 5-second alert visibility, 15-second total and 15-second missing-telemetry proposals.

Critical event evaluation/push must not wait for periodic refresh. Sustained latency, saturation and budget burn still need metric-based windows and scenario-specific thresholds. Prioritize alerting within observability, never block payment execution.

| Severity | Example / response |
|---|---|
| Critical — P0 | Database unavailable or integrity violation; immediate |
| High — P1 | Sustained latency or excessive burn; prompt |
| Medium — P2 | Growing resource use; early warning |
| Low — P3 | Routine scaling; informational |

![Alert-first logical information flow with approved timing targets.](assets/alert-first-observability.svg)

| Data type | Retention |
|---|---|
| Raw metrics | 7 days |
| Aggregated metrics | 1 year |
| Application logs / traces | 7 days each |
| Incident records / experiment results | Entire program lifecycle |
| Security and operational audit | Entire program lifecycle |
| Availability and error-budget history | Minimum 1 year |
| Financial transaction records | Entire program lifecycle |

Collector failure must not interrupt banking; buffer within safe resource bounds, show incomplete telemetry, resume collection automatically and identify loss. Benchmark full tracing at 500 TPS demand; any reduction in coverage must be visible and explicitly approved. Sampling is an open design question, not authorization to weaken 100% coverage.

### 7.8 Maintainability and controlled deployment

| ID | Requirement |
|---|---|
| NFR-MA01 | Maintain clear separation between application, domain and infrastructure layers. |
| NFR-MA02 | Support independent deployment of components where appropriate. |
| NFR-MA03 | Externalize configurable thresholds, timeouts, retry policies and resource limits. |
| NFR-MA04 | Maintain version-controlled application code, infrastructure configuration and dashboards in GitHub. |
| NFR-MA05 | Support reproducible environment setup through Docker Compose. |
| NFR-MA06 | Automate build, test and validation through CI/CD pipelines. |
| NFR-MA07 | Support controlled deployment and rollback. |
| NFR-MA08 | Maintain backward compatibility during incremental deployments where required. |
| NFR-MA09 | Maintain operational runbooks and troubleshooting guides. |
| NFR-MA10 | Support database schema migration and safe recovery from unsuccessful migrations. |
| NFR-MA11 | Maintain automated regression tests for critical business journeys. |
| NFR-MA12 | Support dependency upgrades without unnecessary changes to business logic. |
| NFR-MA13 | Maintain traceability between requirements, architecture, implementation and test evidence. |
| NFR-MA14 | Support configuration validation, versioning and rollback. |
| NFR-MA15 | Detect unauthorized configuration changes and configuration drift. |

| Metric | Approved target |
|---|---|
| Clean setup, excluding initial image downloads | ≤ 15 min |
| Individual application deployment | ≤ 2 min |
| Application rollback | ≤ 2 min |
| Critical domain logic coverage | ≥ 90% |
| Overall backend unit test coverage | ≥ 80% |
| Critical journey regression coverage | 100% |
| Infrastructure configuration in version control | 100% |
| Requirements-to-test traceability | 100% |

Demonstrate rolling deployment, health validation before admitting traffic, graceful draining, automated rollback for defined failures, versioned configuration/last-known-good recovery, and deployment-event correlation with incidents, alerts and impact. Feasibility in Docker Compose remains to be demonstrated; approved targets are not silently relaxed.

Telemetry failure must not interrupt otherwise eligible payment processing. Controlled rolling deployment, compatible rollback, versioned configuration validation, drift detection and last-known-good recovery require technical and business validation. Schema migrations preserve financial integrity and compatibility. Testing runtime must be independently removable without affecting permanent capabilities.

## 7.9 Cybersecurity enhancement — mandatory V1 requirements


![Cybersecurity control framework. Conceptual, not runtime evidence.](assets/cyber-framework.svg)

### 7.9.1 Security detection and alerting

| ID | Mandatory requirement |
|---|---|
| SD-01 | Detect repeated authentication failures using configured thresholds. |
| SD-02 | Correlate suspicious session and identity events. |
| SD-03 | Detect automated API abuse using request frequency and access patterns. |
| SD-04 | Detect unauthorized service access. |
| SD-05 | Detect unauthorized database access. |
| SD-06 | Detect unauthorized messaging access. |
| SD-07 | Detect unauthorized privileged operations. |
| SD-08 | Detect unauthorized configuration changes. |
| SD-09 | Detect vulnerable or untrusted release artifacts. |
| SD-10 | Detect security monitoring disruption. |
| SD-11 | Correlate suspicious payment activity using AML and Fraud signals. |

![Security detection flow. Conceptual, not runtime evidence.](assets/cyber-detection.svg)

### 7.9.2 Threat containment and isolation

| ID | Mandatory requirement |
|---|---|
| CT-01 | Revoke compromised customer sessions and associated tokens. |
| CT-02 | Temporarily restrict compromised customer identities. |
| CT-03 | Apply targeted API rate limiting or blocking. |
| CT-04 | Revoke compromised service credentials and restrict access. |
| CT-05 | Remove compromised instances from routing and isolate inbound and outbound access. |
| CT-06 | Revoke compromised database credentials and terminate affected connections. |
| CT-07 | Restrict compromised messaging identities. |
| CT-08 | Reject unauthorized configuration or restore verified trusted configuration. |
| CT-09 | Block untrusted artifacts and isolate affected instances. |
| CT-10 | Restrict affected regional traffic and recovery eligibility. |

![Targeted containment. Conceptual, not runtime evidence.](assets/cyber-containment.svg)

### 7.9.3 Continuous cybersecurity assurance

| ID | Mandatory requirement |
|---|---|
| CCA-01 | Periodically reassess evolving threats after production. |
| CCA-02 | Assess emerging threats, vulnerabilities and industry incidents for applicability. |
| CCA-03 | Evaluate preventive, detective, containment and recovery control effectiveness. |
| CCA-04 | Strengthen controls where gaps are identified. |
| CCA-05 | Manage new threats requiring baseline changes through formal change requests. |
| CCA-06 | Update requirements, architecture, scope, testing and operational procedures. |
| CCA-07 | Independently validate changes and obtain applicable Information Security clearance. |

![Continuous security assurance. Conceptual, not runtime evidence.](assets/cyber-continuous.svg)

### 7.9.4 Cyber-aware recovery

| ID | Mandatory requirement |
|---|---|
| CRR-01 | Distinguish operational failures from suspected or confirmed security incidents. |
| CRR-02 | Assess security readiness of recovery destinations. |
| CRR-03 | Prevent recovery into compromised or unverified affected environments. |
| CRR-04 | Verify artifact and configuration integrity before recovery. |
| CRR-05 | Verify compromised credentials are revoked or replaced. |
| CRR-06 | Preserve forensic and incident evidence before destructive remediation where feasible. |
| CRR-07 | Require authorized human approval for cyber recovery. |
| CRR-08 | Independently validate technical, business, financial and security outcomes. |
| CRR-09 | Prevent premature security incident closure. |
| CRR-10 | Durably audit recovery decisions, approvals and actions. |

![Cyber-aware recovery. Conceptual, not runtime evidence.](assets/cyber-recovery.svg)

### 7.9.5 Cyber Security Posture Dashboard

| ID | Mandatory requirement |
|---|---|
| CSP-01 | Display persistent posture across all six modules. |
| CSP-02 | Display independent technical, business and security status. |
| CSP-03 | Display active incidents by severity and component. |
| CSP-04 | Display detection, containment and recovery metrics. |
| CSP-05 | Display security trends and control effectiveness. |
| CSP-06 | Display recovery readiness and failed mandatory conditions. |
| CSP-07 | Identify stale or unavailable security telemetry. |
| CSP-08 | Restrict sensitive incident details by role. |
| CSP-09 | Derive posture from actual backend events and verified controls. |
| CSP-10 | Retain historical incident and recovery evidence. |
| CSP-11 | Expose authorized containment and recovery workflows. |
| CSP-12 | Support new threat categories through approved changes. |

![Security posture dashboard. Conceptual, not runtime evidence.](assets/cyber-posture.svg)

### 7.9.6 Software supply chain security

| ID | Mandatory requirement |
|---|---|
| SSC-01 | Maintain dependency and container inventory. |
| SSC-02 | Pin approved dependencies, images and workflows using immutable references where supported. |
| SSC-03 | Scan source code for vulnerabilities. |
| SSC-04 | Scan dependencies and images for known vulnerabilities. |
| SSC-05 | Detect exposed secrets. |
| SSC-06 | Restrict unauthorized source and pipeline changes. |
| SSC-07 | Enforce least privilege for build and deployment identities. |
| SSC-08 | Generate a Software Bill of Materials (SBOM) for each approved release. |
| SSC-09 | Sign artifacts and verify authenticity and integrity before deployment. |
| SSC-10 | Block untrusted or unauthorized artifacts. |
| SSC-11 | Trace source, build, security assessment and deployed release. |
| SSC-12 | Reassess deployed software against newly disclosed vulnerabilities. |
| SSC-13 | Detect unauthorized production configuration changes. |
| SSC-14 | Support controlled restoration to verified trusted releases. |
| SSC-15 | Use short-lived, scoped CI/CD credentials. |
| SSC-16 | Separate build, publish, release and deployment authorities. |
| SSC-17 | Protect production deployment environments. |
| SSC-18 | Prevent untrusted workflows from accessing privileged credentials. |
| SSC-19 | Restrict CI runner network access; validate feasibility and document any unresolved limitations before G2. |
| SSC-20 | Independently verify release eligibility outside unrestricted build authority. |
| SSC-21 | Support independently authorized emergency deployment suspension. |
| SSC-22 | Capture durable mandatory audit evidence for CI/CD identity and deployment activities. |

![Secure software supply chain. Conceptual, not runtime evidence.](assets/cyber-supply.svg)

### 7.9.7 Cross-cutting controls and targets

Reuse existing inline preventive controls and asynchronous observability. P0 confirmed compromise or critical control failure: immediate containment assessment; P1 suspected compromise: immediate investigation; P2 repeated denied access: investigate; P3 isolated denied access: record and correlate. Directly detectable critical events ≤5 s; alert visibility ≤1 s after detection; total ≤6 s; correlated threats measured from sufficient evidence. Posture refresh ≤5 s; stale telemetry detection ≤10 s; instrumentation overhead within existing 5 ms P95 budget. No exposed secrets in telemetry; durable mandatory audit independent of telemetry with zero acknowledged loss and 100% privileged action coverage.

Configured access denial, rate limiting and untrusted deployment blocking are automatic. Disruptive session or credential revocation, instance isolation and cyber failover require authorized human action. Verify both inbound and outbound isolation, preserve evidence and financial commitments; release or compensate only on confirmed unsuccessful outcomes under PA-001. Unknown external outcomes require reconciliation, never blind reversal or resubmission. Verify unaffected instances before redirecting traffic.

Recovery requires trusted software, configuration, credentials, network isolation, data integrity, containment, fresh monitoring and applicable authorization. Failed or unknown mandatory conditions block affected recovery, not independently safe unrelated services. Measure incident onset (estimated if unknown), detection, authorization, verified containment, remediation, recovery authorization, technical restoration, business restoration and final security clearance separately. Scenario-specific cyber time targets remain open; existing operational targets remain unchanged. Security clearance is independent of technical and business restoration.

Posture: Normal (no known active threat and current monitoring), Elevated (suspicious activity), Critical (confirmed compromise or critical control failure), Contained (verified isolation pending assurance), Unknown (insufficient or stale information). Contained cannot automatically become Normal. Display blocked requests, incident severity, detection/containment time, unauthorized postings and recovery readiness; business view shows affected customers, held payments, confirmed loss and financial integrity. No invented savings or hardcoded runtime metrics.

Supply chain: approved digest, signature and build provenance; mandatory scans and independent security clearance. Candidate tools remain subject to architecture feasibility: Bandit/Semgrep, Trivy, Gitleaks, OWASP ZAP, Syft, Cosign and Checkov. Application Engineering owns static scanning; Platform/DevOps dynamic scanning and build controls; Information Security specialist penetration testing and clearance. Engineering remediates; Quality Engineering validates integrated controls; SRE coordinates operations.

Post-production assessment: ongoing advisory monitoring, proposed quarterly formal threat review, immediate critical vulnerability assessment, proposed weekly and release dependency scans, material-change architecture reassessment, risk-based penetration testing and proposed annual comprehensive reassessment. Information Security accountable; TPM coordinates program changes, Technology and Information Security assume BAU ownership after Warranty. Assess threats before local exploitation; emergency containment and emergency change followed by retrospective validation and approval. No waiver of mandatory security or financial integrity.

No standalone SIEM, autonomous AI remediation, cyber vault or enterprise forensic platform. Same-host logical regions cannot demonstrate independent physical host compromise recovery. Reuse existing Command Centre, observability and Operational Control Service; persistence, roles, token revocation, isolation mechanisms, thresholds, capacity and costs remain subject to PLN-003/001 review.

## 8. Acceptance criteria

| ID | Requirement |
|---|---|
| AC01 | Both GMT and International Wire journeys are fully functional end to end. |
| AC02 | All six Command Centre modules are operational. |
| AC03 | All eight resilience scenarios are successfully executed and validated. |
| AC04 | Approved performance targets are demonstrated under defined workloads. |
| AC05 | Technical and business recovery objectives are independently achieved. |
| AC06 | Zero duplicate debits, lost acknowledged transactions or unexplained financial discrepancies. |
| AC07 | Automated recovery and manual operational intervention are demonstrated. |
| AC08 | Real metrics, logs, traces and prioritized alerts are available. |
| AC09 | Availability, error budgets and production change impacts are measurable. |
| AC10 | Approved security controls are implemented and validated. |
| AC11 | Automatic scaling, manual override and controlled deployment are demonstrated. |
| AC12 | All mandatory requirements have corresponding test evidence. |
| AC13 | Operational runbooks, recovery procedures and support documentation are complete. |
| AC14 | No unresolved critical defects or financial integrity violations at production authorization. |

All approved baseline requirements are mandatory V1. Out-of-scope items are explicitly excluded; deferral requires formal approval through change control. No scenario or NFR is downgraded because implementation is difficult.

Acceptance principles:

- Technical recovery alone does not establish business recovery.
- A green dashboard does not establish financial integrity.
- Implementation without evidence is not acceptance.
- Unresolved financial integrity or critical security violations cannot be waived for production authorization.
- Other exceptions require explicit Program Owner approval, residual-risk documentation and mitigation.
- Monthly/annual availability cannot be conclusively demonstrated within the eight-week lifecycle; validate measurement, budget calculations and observed test/operational periods.

PA-001 acceptance extensions: demonstrate atomic posting and reservation consumption; idempotent compensation; safe unknown-outcome handling; distinct Bank ACK, Network ACK and settlement confirmation; bounded retry ownership; fencing and safe replica promotion; regional readiness and zero acknowledged financial loss within scope; independent recovery and TTRR measurement; secure degraded operation; compatible deployment/configuration/schema recovery; and permanent capability validation after testing runtime removal. Verify removed testing controls cannot be invoked. All eight operational scenarios remain mandatory; cybersecurity scenarios are additional. Financial integrity and mandatory security take precedence over recovery speed; record and investigate breaches.

### Cybersecurity acceptance extensions

| ID | Mandatory requirement |
|---|---|
| CYAC-01 | 100% mandatory cybersecurity requirements validated. |
| CYAC-02 | All 11 adversarial scenarios pass. |
| CYAC-03 | Zero unauthorized access across tested boundaries. |
| CYAC-04 | Zero unauthorized financial postings. |
| CYAC-05 | Zero unauthorized privileged operations. |
| CYAC-06 | Directly detectable critical security event detection ≤5 seconds. |
| CYAC-07 | Critical alert visibility ≤1 second after detection. |
| CYAC-08 | 100% mandatory security audit coverage. |
| CYAC-09 | Zero acknowledged mandatory security audit loss. |
| CYAC-10 | Zero unauthorized recovery into compromised environments. |
| CYAC-11 | 100% approved artifact signature and digest verification. |
| CYAC-12 | 100% approved releases with SBOM. |
| CYAC-13 | Zero unresolved critical security vulnerabilities at production authorization. |
| CYAC-14 | Independent Information Security clearance mandatory. |
| CYAC-15 | Continuous cybersecurity assurance handover complete. |
| CYAC-16 | Zero unauthorized deployments in tested scenarios. |
| CYAC-17 | Independent verification of CI/CD containment and recovery before authorized resumption. |

G2: baseline scope/design/effort/test coverage and risks. G3: mandatory scenarios and independent evidence. G4: trusted release and Security clearance. G5: production controls and removal of temporary privileges. G6: continuous assurance handover. Mandatory failures cannot be waived.

## 9. Requirements governance and traceability

### 9.1 Baseline and approval provenance

The planning discussion approved FR-C01–08, payment journeys, the funds reservation model with controlled retries, FR-R01–07, BI-01–08 with revised BI-03, all six Command Centre modules, RS01–08, all eight NFR categories and AC01–14. The final “publish the doc” instruction and current publication request authorize consolidation and publication.

| Approval topic | Source anchor in planning chat |
|---|---|
| Customer scope / journeys | Questions 2–3; subsequent explicit approval summaries |
| Screening | Question 4B; cross-product elevated-risk approval |
| Funds / retries | Question 4C; “yes with an assumption that retries are considered” |
| Command Centre | Questions 5–11; six-module completion summary |
| Scenarios | Question 12; “retain all 8” |
| Performance | Question 13 revisions; approved target table |
| Availability | Question 14 revisions; NFR-AV01–25 approval |
| Recovery / integrity | Questions 15–16 approvals |
| Scaling | Question 17 discussion; final automatic-primary/manual-safeguard approval |
| Security / observability / maintainability | Questions 18–20 approvals; revised alert-first targets |
| Acceptance / publication | Questions 21–22; final publication authorization |

Original IDs are preserved. Unnumbered approved rules and numerical targets remain normative; no invented source IDs have been assigned. Architecture must map each requirement to design and implementation; PLN-004 must map each to tests and evidence; GOV-001 maintains consolidated bidirectional traceability, gaps and exceptions.

PA-001: all eight amendment reviews approved by Program Owner on 2026-12-10. Preserve original approval history above; supersede the original funds model with Sections 4.1–4.5. GOV-001 must map 100% of mandatory requirements to architecture, delivery activities, tests and evidence; individual traceability remains pending.

### 9.2 Initiation and planning consistency review

| Check | Finding / treatment |
|---|---|
| Objectives and scope | BO01–06, two products and all RS01–08 retained |
| G1 status | Current upstream files record Conditional GO on 2026-12-08; kickoff's statement that files still said pending is historical and superseded |
| Authorization | Planning only; G2 still required for application development |
| Capacity | 160 total − 8 actual Initiation = 152 remaining; 120 pre-release − 8 = 112 gross; less 18 reserve = 94 net; 40 Warranty retained |
| Financial baseline | CAD $410,000 L0, $83,500 annual net benefit, 1.14% five-year ROI, 4.91-year payback remain hypothetical and unchanged |
| Error-rate distinction | 0.30% → 0.21% initiation business-case projections are not the approved ≤ 0.1% normal-load engineering target |
| Benefit scope | Impacted transaction value does not equal loss; runtime loss model remains unresolved; PLN-001 retains financial reassessment |
| Operational targets | INI-002 proposed startup ≤ 5 min, shutdown ≤ 2 min, reset ≤ 2 min, recurring hosting $0 and maintenance ≤ 2 h/month; carry forward for explicit planning validation, not silently merge with approved ≤ 15 min clean setup |
| Governance | GOV-001 remains deferred under EXC-001 and required before G2 |
| Document versions | Upstream headers say 1.0 while revision histories include 1.1; reviewed content is identified by blob SHA below; upstream files are not altered |

Requirements have been reviewed against the approved Program Charter (INI-001) and Opportunity & Feasibility Assessment (INI-002).

### Cybersecurity amendment governance

Map all new IDs to existing requirements, architecture, WBS, tests and evidence in GOV-001; overlapping controls are complementary refinements, not separate implementation obligations. Preserve all original IDs. Formal planning change ID pending. Before G2 reconcile scope, capacity, costs, schedule, recurring assessment effort and test strategy; after G2 use formal CR for baseline changes. Historical capacity and financial figures below remain historical pending reconciliation.

## 10. Constraints and unresolved decisions

### 10.1 Delivery constraints

Remaining net pre-release capacity is 94 hours for Planning, Execution, Pre-Production and Production, plus 18 hours reserve and 40 hours Warranty. The six-week release/eight-week closure goals remain. Detailed effort and sequencing belong in PLN-001; no refreshed actual-hours estimate is inferred here.

Initiation hardware baseline: Apple M1 ARM64, 16 GB physical RAM, 112 GB available storage, Docker 8 CPUs / 7.75 GiB memory. These are historical readiness values, not current measurements. Full concurrent-stack capacity remains unvalidated.

The principal planning risk is delivering all eight scenarios and approved NFRs within capacity. Resolve through architecture optimization and bottom-up estimation; scope or target changes need explicit approval.

![Remaining lifecycle, pre-release and Warranty capacity.](assets/program-capacity.svg)

### 10.2 Architecture decisions and outstanding validation

The following labels are document tracking labels, not approved requirement IDs.

| Open decision | Resolution artifact / required consideration |
|---|---|
| Service boundaries and technology selection | Conditionally approved in PLN-003; validate ARM64 compatibility, resource capacity and deployment feasibility |
| Observability integration | Stack conditionally approved in PLN-003; validate integration, versions, retention, overhead and capacity |
| Workload and fault tools | Mechanisms conditionally approved in PLN-003; validate permissions, isolation, effectiveness and safe removal |
| Risk policy detail | PLN-003: product thresholds, windows, flag expiry, degraded risk-profile handling and concurrency-safe enforcement |
| Retries and transaction control | Ownership and integrity mechanisms approved in principle; validate exact retry parameters, concurrency and recovery behavior |
| Persistence and failover | Architecture conditionally approved; validate replication, fencing, messaging durability, zero RPO and recovery feasibility |
| Scaling and resources | PLN-003 / PLN-001: min/max counts, cooldowns, thresholds, resource allocations and full-stack benchmarking |
| Security mechanisms | Architecture conditionally approved; validate identity, TLS, certificate lifecycle, authorization and degraded-operation controls |
| Availability policy | PLN-003 / PLN-004: denominators, overlap handling, maintenance/experiment exclusions, change-failure-rate definition and thresholds |
| Alert evaluation | PLN-003 / PLN-004: severity/escalation thresholds, metric windows, event paths and scenario-specific detection |
| Trace retention and buffering | PLN-003: storage capacity, safe buffers and any proposed sampling; coverage reduction requires approval |
| Deployment controls | PLN-003: feasible rolling deployment, draining and rollback implementation in Compose |
| Recovery measurement | PLN-004: start/stop boundaries, dependency-restoration clocks, stability windows, TTRR target and evidence |
| Workload and test methodology | PLN-004: mixes, durations, peak/stress expectations, test cases and acceptance evidence |
| Delivery and investment | PLN-001: bottom-up hours, sequencing, critical path, L2 cost, financial model and benefit validation |
| Initiation operational proposals | PLN-001 / PLN-004: explicitly validate startup/shutdown/reset and maintenance targets |
| Governance exception | Complete GOV-001 / EXC-001 before G2 |

PLN-003 v0.2 conditionally approves architecture mechanisms and technology selections. Earlier open design-choice descriptions above are historical where superseded by PLN-003; implementation feasibility, exact parameters, durability and individual traceability remain open until verified.

## 11. Visual publication requirements

Standalone SVGs under `assets/` use relative Markdown image paths, responsive viewBox sizing, preserved aspect ratios, accessible titles/descriptions, system fonts and explicit high-contrast colors on an opaque white canvas consistent with Initiation. No JavaScript, external fonts, foreignObject or external dependencies are permitted.

Diagrams are modular so mobile rendering does not require shrinking a full architecture onto one canvas. Desktop layout is represented separately from tile detail. All sample dashboard values are explicitly simulated; logical diagrams do not approve technology or deployment decisions. Adjacent tables/prose remain the authoritative accessible text.

Every asset must be rendered and inspected at desktop and mobile widths before publication. GitHub mobile-app rendering cannot be claimed verified without a direct client test; publication verification records the actual test conditions and remaining limitations.

### 11.1 Pre-publication validation record

All 15 SVG assets were rendered in headless Chrome at viewport widths of 1280, 390 and 320 CSS pixels, in both light and dark surroundings (90 render cases). Automated geometry checks found no text overlap, clipped labels or card overflow. Desktop and mobile previews were visually inspected; the six-tile overview was simplified to improve small-screen label readability. Assets use a fixed white canvas so text contrast is preserved in both host themes. All relative image references and SVG XML were checked.

This is browser-based validation of SVGs under representative Markdown image sizing, not a direct test of GitHub's production desktop/mobile renderer or native iOS/Android app. Those client-specific rendering conditions remain unverified. The SVGs contain only self-contained standard vector/text elements, and all substantive information is also available in adjacent Markdown text. No live or measured dashboard results are claimed.

PA-001: the preceding validation record applies to v1.0 only. Amended SVGs require fresh desktop/mobile and light/dark inspection before publication; no new browser or native-client validation is claimed here.

Cyber amendment: eight new conceptual SVGs require desktop/mobile visual inspection; previous validation does not cover these assets.

## 12. Revision history

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-09 | Consolidated approved Step 1 baseline, preserved IDs/revised targets, separated open decisions, reconciled initiation sources and added responsive SVG visuals under publication authorization |
| 1.1 | 2026-12-10 | PA-001: approved financial posting, lifecycle, recovery, durability, Warranty, security, acceptance, traceability and business context amendments; engineering evidence pending |
| 1.2 | 2026-12-13 | Approved cybersecurity requirements and consolidation approach; artifact review and cross-baseline reconciliation pending |
| 1.3 | 2026-12-13 | Program Owner approved CYB-11, SSC-15–22, CYAC-02 update and CYAC-16–17; 19 scenarios and 57 formal executions. Individual traceability, delivery rebaseline and engineering validation pending; desktop/mobile visual review deferred. |

### Baseline V2 requirements governance — 2026-12-28

The approved V2 traceability artifact is active without retiring or weakening any original requirement. Its 1,119 records are mapped to R1, R2 and R3 release gates and retain candidate engineering/validation WBS, applicability review, formal test status and release evidence fields. `Not Run` remains a valid status until formal evidence exists.

Release acceptance is cumulative: R1 and R2 carry forward applicable prior scope and regression; R3 adds enterprise and cyber resilience. Mandatory security, financial-integrity, recovery, reconciliation, production validation, cleanup and operational handover controls remain compulsory. Engineering completion is expressly not requirement acceptance.

## Baseline V2 — Release applicability and acceptance

This section governs release applicability under Baseline V2.
Original requirement identifiers, mandatory acceptance thresholds,
financial controls and technical specifications remain authoritative.
Earlier standalone Warranty and G5/G6 lifecycle provisions are
superseded by the release lifecycle defined here.

### Functional requirements

| Requirement | R1 — GMT | R2 — Wire | R3 — Enterprise |
|---|---|---|---|
| FR-C01–C03 | Initial delivery | Cumulative regression | Cumulative regression |
| FR-C04 | Future scope | Initial delivery | Cumulative regression |
| FR-C05–C07 | GMT applicability | Extend to Wire | Cumulative regression |
| FR-C08 | GMT applicability | Extend to Wire | Enterprise regression |
| BI-01–BI-08 | Applicable GMT integrity controls | Cross-product applicability | Enterprise assurance |

All other applicable functional, business and non-functional
requirements retain their individual release mappings in the
authoritative traceability register.

Unreleased functionality must remain inaccessible through both
customer interfaces and backend authorization boundaries.

### Operational resilience scenarios

| Scenario | Initial release |
|---|---|
| RS-01 — Downstream unavailable | R1 |
| RS-02 — Downstream latency | R1 |
| RS-03 — Traffic surge | R2 |
| RS-04 — Instance failure | R1 |
| RS-05 — Database failover | R2 |
| RS-06 — Messaging backlog | R2 |
| RS-07 — Regional failure | R3 |
| RS-08 — Partial transaction | R1 |

### Cybersecurity scenarios

| Scenario | Initial release |
|---|---|
| CYB-01 — Credential abuse | R1 |
| CYB-02 — Session compromise | R1 |
| CYB-03 — Compromised application service | R2 |
| CYB-04 — Service credential compromise | R2 |
| CYB-05 — Untrusted artifact | R1 |
| CYB-06 — Unauthorized configuration | R1 |
| CYB-07 — Payment API abuse | R1 |
| CYB-08 — Unauthorized privileged recovery | R2 |
| CYB-09 — Monitoring disruption | R1 |
| CYB-10 — Destructive data compromise | R3 |
| CYB-11 — CI/CD identity compromise | R3 |

Scenario deferral does not waive foundational security,
capacity, messaging durability or financial integrity controls
required by an earlier release.

### Cumulative acceptance

| Release | Operational scenarios | Cyber scenarios | Total |
|---|---:|---:|---:|
| R1 | 4 | 6 | 10 |
| R2 | 7 | 9 | 16 |
| R3 | 8 | 11 | 19 |

The original minimum of 57 formal scenario executions remains
mandatory, together with applicable cumulative regression.

All eight original non-functional requirements retain their
approved thresholds, including 99.95% availability, critical
detection within five seconds, alert generation within one
second and zero acknowledged transaction loss.

### Financial integrity

Compliance screening precedes fraud assessment. The approved
posting lifecycle remains reservation, atomic customer debit
and clearing credit with reservation consumption, durable
submission intent, external submission, verified outcome
and settlement accounting.

Compensating credit is permitted only for a confirmed
unsuccessful outcome. Unknown outcomes remain controlled,
pending verification and reconciliation.

### Production lifecycle

Each release requires at least 14 calendar days of operational
transition before explicit G3 production authorization.
Mandatory integrated, performance, security, resilience,
UAT, OAT, reconciliation, KT and reverse-KT evidence must
be accepted before authorization.

Production deployment is followed by authorized validation,
temporary testing runtime and permission removal,
post-cleanup regression and formal production exit.

A failed exit requires controlled support, remediation or
rollback. It does not establish successful production exit.

The permanent Banking Transaction, Observability and
Operational Control planes remain available for released scope.
Temporary workload and failure-injection runtime is removed
after release validation; source, configuration and evidence
remain retained.

There is no standalone Warranty phase in V2.
G4 is consolidated program closure after all release exits.

Engineering completion and mapped WBS status do not establish
formal requirement acceptance. All AC-01–14 and CYAC-01–17
controls remain mandatory according to release applicability.

[Authoritative release traceability](../00-program-governance/registers/traceability.csv)
