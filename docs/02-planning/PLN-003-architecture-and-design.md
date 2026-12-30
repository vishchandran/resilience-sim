# PLN-003 — Architecture & Design

<!-- BASELINE-V2-PRECEDENCE -->
> **Baseline V2 — Active delivery baseline.** See [Baseline V2 — Release architecture addenda](#baseline-v2--release-architecture-addenda). The approved V2 amendment takes precedence over superseded V1 dates, financial estimates, single-release sequencing and standalone Warranty or G5/G6 provisions. Original mandatory requirements, technical controls and historical approval records remain retained. Integrated publication acceptance is pending.


**Program:** Enterprise Resilience Simulation Program\
**Phase:** 02 — Planning\
**Version:** 1.1\
**Status:** Approved\
**Approval Date:** December 13, 2026\
**Approving Authority:** Program Owner\
**Stage Gate:** G2 — Planning Baseline Review\
**Requirements Baseline:** PLN-002 — Requirements Specification\


**Editorial amendment — December 9, 2026:** Added business context
and technology solution overview. Architecture decisions, technical
design and conditional approval remain unchanged.

---

<!-- CYBER-CONSOLIDATION-V04 -->
<!-- FINAL-CONSISTENCY-V04 -->

**Review notice:** Consolidated logical design; current document approval, visual review, individual requirements mapping and G2 remain pending. Historical approvals are preserved.


### Version history

| Version | Date | Phase | WBS / Decision reference | Change summary | Updated sections |
|---|---|---|---|---|---|
| 1.0 | Dec 13, 2026 | Planning | G2 | Approved architecture baseline | Entire document |
| 1.1 | Dec 14, 2026 | Execution | WBS-001.02 / DEC-016 | Introduced service-specific database network isolation | [Section 2.4.1](#241-database-ownership-and-persistence-boundaries), [Section 2.5.2](#252-network-architecture-and-trust-boundaries), [Diagram INFRA-02A](assets/architecture/05-infrastructure/INFRA-02A-service-data-isolation.svg) |

Version 1.1 was updated during Phase 03 — Execution,
as part of WBS-001.02. The original G2 architecture
baseline remains preserved in Git history.

The December 13 approval date refers to the original
architecture baseline. DEC-016 records approval of
the execution design refinement on December 14, 2026.

## 1. Business Context & Architecture Overview

### 1.1 Business Problem

International payment services depend on interconnected applications,
databases, infrastructure and external payment networks. Failures within
these dependencies can disrupt customer journeys, delay transactions,
create financial exposure and undermine customer trust.

Traditional infrastructure and application monitoring often identifies
individual component failures without providing a complete understanding
of their business impact.

Furthermore, restoring technical services does not necessarily mean that
affected transactions have been recovered, outstanding payments have
been reconciled or financial integrity has been restored.

The business therefore requires an integrated resilience capability
that connects technical health, customer experience, transaction
integrity and business recovery.

### 1.2 Proposed Technology Solution

The Enterprise Resilience Simulation Platform demonstrates how a
financial institution can proactively detect disruptions, contain
failure propagation, maintain critical payment services and recover
affected transactions without compromising financial integrity.

The architecture combines:

- Resilient payment processing and distributed failure containment.
- Real-time, correlated metrics, logs, traces and business outcomes.
- Automated and authorized operational recovery.
- Transaction reconciliation and financial integrity assurance.
- Controlled failure simulation to validate resilience effectiveness.

The Enterprise Resilience Command Centre provides a unified view of
technical health, business impact and recovery progress.

### 1.3 Document Purpose

Define the target architecture, technical design, resilience mechanisms,
security boundaries, deployment model and capacity assumptions supporting
the Enterprise Resilience Simulation Program.

The architecture supports two international payment products:

- Global Money Transfer (GMT).
- International Wire.

The system provides real transaction processing, controlled failure
simulation, correlated observability and independently measurable
technical and business recovery.

---

## 2. Architecture & Design

### 2.1 Architecture Principles & Design Overview

#### 2.1.1 Four-plane architecture

![ARCH-01 — Four-plane architecture](assets/architecture/01-principles/ARCH-01-four-plane-architecture.svg)

| Plane | Responsibility | Lifecycle |
|---|---|---|
| Banking Transaction | Payment processing, domain services and financial integrity | Permanent |
| Observability | Telemetry, alerting, availability and service-level measurement | Permanent |
| Operational Control | Scaling, failover, recovery and assurance | Permanent |
| Simulation and Testing | Synthetic workloads and controlled failure injection | Temporary |

The Banking Transaction Plane does not depend on observability or
simulation services to process otherwise eligible transactions.
Operational Control coordinates recovery without becoming a synchronous
dependency of payment processing.

#### 2.1.2 Design principles

| Principle | Architectural implication |
|---|---|
| Financial integrity first | Availability must not compromise balances, screening or transaction correctness. |
| Failure isolation | Independent service and infrastructure boundaries contain disruptions. |
| Decentralized resilience | Services enforce local timeout, retry, circuit-breaker and concurrency policies. |
| Centralized visibility | Technical and business outcomes are correlated through the Command Centre. |
| Independent recovery | Technical restoration does not automatically establish business recovery. |
| Controlled intervention | Automated and manual recovery actions follow authorization, readiness and audit controls. |
| Separation of concerns | Application, domain and infrastructure responsibilities remain distinct. |
| Removable testing runtime | Failure injection and workload generation are isolated from permanent operational capabilities. |

#### 2.1.3 Engineering and validation architecture

![ARCH-02A — Engineering runtime](assets/architecture/01-principles/ARCH-02A-engineering-runtime.svg)

During engineering, integration, pre-production and authorized production
validation, all four planes operate together.

Synthetic workloads exercise actual banking APIs. Controlled experiments
introduce failures at defined boundaries. Telemetry and recovery evidence
are generated by the running system rather than fabricated dashboard data.

#### 2.1.4 Production and warranty architecture

![ARCH-02B — Steady-state runtime](assets/architecture/01-principles/ARCH-02B-steady-state-runtime.svg)

Following production validation:

- Remove the Simulation and Testing runtime through its Docker Compose profile.
- Revoke active workload-generation and failure-injection permissions.
- Retain source code, configurations and historical experiment evidence.
- Retain all six Command Centre modules; testing-related modules become
  historical and read-only.
- Preserve the external payment network simulators as functional dependencies.
- Validate banking, observability and operational recovery after removal.

#### 2.1.5 Architectural boundaries

| Boundary | Design position |
|---|---|
| Regional resilience | Two logically isolated regions on one physical host; not genuine geographic disaster recovery. |
| External payment networks | Independent, persistent simulators with product-specific behaviour. |
| Customer experience | Customer Banking Simulator uses actual backend APIs. |
| Operational experience | Enterprise Resilience Command Centre consumes actual system telemetry and business outcomes. |
| Recovery authority | Deterministic, policy-driven controls with authorized human intervention. |
| Financial correctness | Unsafe processing is blocked rather than prioritizing availability over integrity. |



##### CY-01 — Cross-cutting cybersecurity

![CY-01 — Cross-cutting cybersecurity](assets/architecture/cybersecurity/CY-01.svg)

Retain four planes; security crosses all planes. Defence in depth, least privilege, assume breach, asynchronous detection and human authorization for disruptive actions. No new SIEM or security microservice.

### 2.2 Service Architecture

[Detailed architecture reference](assets/architecture/02-services/service-design-reference.md)

#### 2.2.1 Logical architecture

Security Assurance is a logical module in the existing Command Centre backend; it recommends but does not execute containment. Operational Control executes independently authorized actions. No new synchronous security dependency for eligible banking requests.


![SVC-01 — Application, domain and infrastructure layers](assets/architecture/02-services/SVC-01-logical-layers.svg)

| Layer | Responsibility |
|---|---|
| Application | Product orchestration, request handling and customer-facing use cases |
| Domain | Financial rules, screening, pricing, transaction lifecycle and reconciliation |
| Infrastructure | Persistence, messaging, external integrations, caching and telemetry |

Domain rules remain independent of framework-specific and infrastructure
implementations. Infrastructure adapters implement the interfaces required
by the application and domain.

Logical layers do not imply separately deployed processes. Deployment
boundaries follow service ownership, scaling and failure isolation needs.

#### 2.2.2 Physical service architecture

![SVC-02 — Product and ingress services](assets/architecture/02-services/SVC-02-product-services.svg)

![SVC-03 — Shared domain services](assets/architecture/02-services/SVC-03-shared-domain-services.svg)

| ID | Service | Primary responsibility |
|---|---|---|
| SVC-01 | API Gateway | Token validation, rate limiting and request routing |
| SVC-02 | CIAM | Authentication, session lifecycle and token issuance |
| SVC-03 | GMT Service | GMT orchestration, lifecycle and product history |
| SVC-04 | Wire Service | Wire orchestration, durable submission and settlement lifecycle |
| SVC-05 | Account and Ledger | Authoritative balances, reservations, postings and settlement accounting |
| SVC-06 | Compliance | Mandatory compliance screening and decision evidence |
| SVC-07 | Fraud and Risk | Fraud screening, velocity and consolidated customer risk |
| SVC-08 | FX and Pricing | Exchange rates, product pricing, fees and quotes |
| SVC-09 | Reconciliation | Discrepancy detection, recovery coordination and assurance |
| SVC-10 | GMT Network Simulator | GMT submission, outcome and inquiry |
| SVC-11 | Wire Network Simulator | Wire acknowledgement, settlement and inquiry |

The API Gateway is stateless with respect to durable business records.
CIAM provides a separately secured authentication endpoint. Customers
authenticate directly with CIAM and use issued tokens for subsequent
banking requests.

#### 2.2.3 Product and shared-service ownership

| Capability | Ownership model |
|---|---|
| Payment orchestration | Separate GMT and Wire services |
| Payment lifecycle | Product-owned state using common domain rules |
| Customer funds | Shared authoritative Account and Ledger service |
| Compliance | Shared service with applicable product policies |
| Fraud and risk | Shared customer risk profile with product-specific thresholds |
| FX and pricing | Shared service with product-specific pricing |
| Reconciliation | Shared service with separate product workers |
| External payment processing | Independent GMT and Wire network simulators |

Both products use the same authoritative ledger to prevent concurrent
spending of the same customer funds. Product-specific clearing and
settlement accounting remain distinguishable within that ledger.

Services do not directly access another service's database.

#### 2.2.4 Compliance and fraud screening

![SVC-04 — Compliance-first screening flow](assets/architecture/02-services/SVC-04-compliance-fraud-screening.svg)

| Screening stage | Policy |
|---|---|
| Compliance | Mandatory applicable checks; stop on rejection or required review |
| Baseline fraud | Mandatory following successful compliance screening |
| Enhanced screening | Conditional on product and customer risk indicators |
| Screening unavailable | Hold rather than bypass required controls |
| Screening evidence | Persist decisions, policy versions and transaction correlation |

Enhanced screening may consider origin, destination, transaction value,
frequency, cumulative exposure and historical customer behaviour.

Exact thresholds and acceptable screening-data freshness remain
configuration decisions requiring validation.

#### 2.2.5 Consolidated customer risk

![SVC-05 — Cross-product risk assessment](assets/architecture/02-services/SVC-05-cross-product-risk.svg)

| Risk indicator | Intended detection |
|---|---|
| Transaction velocity | Abnormal transaction frequency |
| Cumulative value | Exposure across multiple payments |
| Repeated low-value payments | Potential structuring patterns |
| Historical behaviour | Deviation from established customer activity |
| Cross-product risk | Elevated risk originating in either payment product |

Payment and screening events update the shared risk profile asynchronously.
Rejected attempts contribute to relevant historical risk information.

Required screening cannot be bypassed because the profile is unavailable
or stale. Refresh or hold the payment according to the applicable policy.

#### 2.2.6 FX and pricing

![SVC-06 — FX quote and confirmation sequence](assets/architecture/02-services/SVC-06-fx-quote-sequence.svg)

The FX and Pricing service owns exchange-rate data, product pricing,
applicable fees, quote expiry and historical quote records.

| Quote attribute | Purpose |
|---|---|
| Quote ID | Identifies the offered pricing |
| Currency pair | Defines source and destination currencies |
| Exchange rate | Establishes the conversion rate |
| Product and fees | Identifies applicable pricing |
| Expiry | Defines the validity period |
| Pricing version | Supports audit and traceability |

An expired quote requires requoting and customer reconfirmation.
Once the payment is financially committed, its agreed exchange rate
is preserved.

#### 2.2.7 FX resilience

![SVC-07 — FX dependency resilience](assets/architecture/02-services/SVC-07-fx-resilience.svg)

| Condition | Behaviour |
|---|---|
| Valid cached rate | Continue eligible quote requests |
| Rate approaching expiry | Proactive refresh |
| Concurrent refresh requests | Coalesce by currency pair |
| Refresh exceeds bounded wait | Throttle or reject new FX-dependent requests |
| Expired rate | Do not issue a new quote using stale pricing |
| Previously committed payment | Preserve committed rate |
| Same-currency payment | Continue if applicable pricing remains available |
| Balance and status inquiry | Continue independently of FX availability |

Monitor quote latency, rate age, refresh failures, coalesced requests,
throttling and unavailable quote requests.

Apply bounded waits, circuit breakers and backpressure to protect the
FX dependency and upstream payment services.

#### 2.2.8 Reconciliation service

![SVC-08 — Reconciliation and recovery ownership](assets/architecture/02-services/SVC-08-reconciliation.svg)

| Trigger | Purpose |
|---|---|
| Event-driven | Investigate transaction or accounting discrepancies |
| Scheduled | Detect unresolved or missing outcomes |
| End-of-cycle | Validate product-specific settlement and accounting |
| On-demand | Support authorized operational investigation |
| Post-recovery | Establish financial consistency following disruption |

Separate GMT and Wire workers allow product-specific reconciliation
schedules, processing limits and settlement semantics.

The Reconciliation service compares authoritative records through
product, ledger and external-network APIs.

It identifies discrepancies and coordinates recovery through the owning
service. It does not directly modify another service's database or
independently adjust customer balances.

#### 2.2.9 External payment networks

| Attribute | GMT Network | Wire Network |
|---|---|---|
| Deployment | Independent simulator | Independent simulator |
| Submission | Synchronous normal path; controlled asynchronous recovery | Asynchronous |
| Acknowledgement | Submission outcome or unknown | Network ACK distinct from settlement |
| Settlement | Product-specific outcome and accounting | Settlement-window dependent |
| Inquiry | Authoritative instruction status | Authoritative instruction and settlement status |
| Idempotency | Persistent instruction reference | Persistent instruction reference |
| Lifecycle | Permanent runtime dependency | Permanent runtime dependency |

Both simulators maintain persistent instruction records and support
idempotent submission and authoritative outcome inquiry.

The simulators remain operational after the removable Simulation and
Testing Plane is disabled.

#### 2.2.10 Wire settlement windows

![SVC-09 — Wire settlement-window behaviour](assets/architecture/02-services/SVC-09-wire-settlement-window.svg)

The Wire Network Simulator models currency-specific settlement calendars,
cut-off times and eligible settlement windows using synthetic,
configurable schedules and accelerated simulation time.

A payment waiting for its next eligible settlement window is not
automatically a technical failure or availability incident.

| Operational measure | Purpose |
|---|---|
| Next eligible settlement window | Expected processing opportunity |
| Pending transaction count and value | Outstanding settlement exposure |
| Oldest pending transaction | Ageing and investigation |
| Queue clearance rate | Ability to process accumulated instructions |
| Commitment risk | Risk of exceeding the expected settlement deadline |

Scheduled waiting must remain distinguishable from technical backlog,
dependency failure and unknown payment outcomes.

Settlement-window queue accumulation and recovery are included in
RS-06 — Messaging Backlog and Backpressure, rather than introducing
an additional mandatory resilience scenario.

#### 2.2.11 Service design constraints

| Constraint | Design response |
|---|---|
| Shared-service failure | Contain through local resilience policies and dependency-aware degradation |
| Financial consistency | Authoritative ledger and idempotent operations |
| Screening failure | Hold rather than bypass |
| Product isolation | Separate orchestration, state and worker limits |
| External uncertainty | Verify authoritative outcome before resubmission |
| Telemetry disruption | Banking processing remains independent |
| Regional failover | Validate dependency, capacity and data readiness before routing |



### 2.3 Payment Flows & Transaction Lifecycle

[Detailed architecture reference](assets/architecture/03-payments/payment-flow-reference.md)

#### 2.3.1 Customer authentication and banking access

![PAY-01 — Customer authentication and authorized banking access](assets/architecture/03-payments/PAY-01-customer-authentication.svg)

Customers authenticate directly through the secured CIAM endpoint.
Subsequent banking requests carry an access token to the API Gateway.

The Gateway validates JWTs locally using cached JWKS. Banking services
independently enforce applicable identity, account ownership and
authorization controls.

CIAM is not called synchronously for every payment.

| CIAM condition | Banking behaviour |
|---|---|
| Available | Normal authentication and session renewal |
| Unavailable | New authentication and renewal unavailable |
| Existing valid token | Continue subject to key freshness and revocation policy |
| Expired or invalid token | Reject request |

Detailed token lifecycle and security boundaries are defined in Section 2.9.

#### 2.3.2 GMT — Validation and screening

![PAY-02A — Request, funds and FX validation](assets/architecture/03-payments/PAY-02A-gmt-request-validation.svg)

![PAY-02B — Mandatory compliance and fraud screening](assets/architecture/03-payments/PAY-02B-gmt-screening.svg)

| Stage | Control |
|---|---|
| Request admission | Authentication, rate limiting and request validation |
| Transaction identity | Persistent transaction ID and client idempotency key |
| Preliminary funds check | Early rejection of insufficient funds |
| FX validation | Confirm quote validity, rate and applicable fees |
| Compliance | Mandatory applicable compliance checks |
| Fraud | Mandatory baseline and conditional enhanced screening |
| Funds reservation | Atomic authoritative funds recheck |

The preliminary funds inquiry is advisory. Only the subsequent atomic
reservation establishes that funds are available for this payment.

A failed mandatory screening check prevents funds commitment and
external submission.

#### 2.3.3 GMT — Normal financial execution

![PAY-03 — GMT normal financial execution](assets/architecture/03-payments/PAY-03-gmt-financial-execution.svg)

**Normal path:** Synchronous GMT processing.

**Financial execution:** Reserve funds, atomically commit the debit and clearing credit, persist submission intent, submit with a stable reference, confirm the external outcome, complete settlement accounting and persist completion before responding.

External submission cannot proceed until the internal debit is confirmed.

If the Ledger response is lost, verify the existing operation before
retrying or submitting externally.

#### 2.3.4 GMT — Degraded and asynchronous processing

![PAY-04A — Confirmed downstream unavailability](assets/architecture/03-payments/PAY-04A-gmt-deferred-processing.svg)

![PAY-04B — Unknown external payment outcome](assets/architecture/03-payments/PAY-04B-gmt-unknown-outcome.svg)

GMT may transition from synchronous processing to durable asynchronous
recovery when permitted by product policy, queue capacity, customer
commitments and applicable risk controls.

| Condition | Behaviour |
|---|---|
| Network unavailable before submission | Evaluate deferred-processing eligibility |
| Deferred processing permitted | Persist accepted pending state and durable recovery intent |
| Deferred processing prohibited | Resolve confirmed unsubmitted debit through compensation |
| External submission outcome unknown | Persist under-verification state and verify |
| Required screening unavailable | Hold without bypassing controls |
| Expired quote before commitment | Requote and obtain customer reconfirmation |

A Bank ACK is returned only after the bank has durably accepted
responsibility for the payment.

An unknown outcome is not treated as a confirmed failure.

#### 2.3.5 International Wire — Internal acceptance

![PAY-05 — Wire internal acceptance and Bank ACK](assets/architecture/03-payments/PAY-05-wire-acceptance.svg)

**Normal path:** Durable asynchronous submission.

Required validation, FX confirmation, screening, funds reservation
and financial commitment occur before Bank ACK.

The product service durably records the accepted payment and submission
instruction using its transactional outbox.

The customer acknowledgement and outbox publication may proceed
independently after durable internal acceptance.

The Bank ACK does not depend on receipt of a Network ACK.

#### 2.3.6 International Wire — Network processing and settlement

![PAY-06 — Wire network submission and settlement](assets/architecture/03-payments/PAY-06-wire-network-settlement.svg)

| Processing stage | Meaning |
|---|---|
| Accepted, awaiting submission | Bank has durably accepted the payment |
| Submitted | External network has acknowledged the instruction |
| Pending settlement window | Waiting for an eligible scheduled window |
| Pending settlement | Instruction accepted; final outcome outstanding |
| Under verification | Authoritative outcome is uncertain |
| Completed | External settlement and internal accounting confirmed |
| Failed | Definitive unsuccessful outcome and required funds resolution confirmed |

Scheduled settlement waiting is distinguishable from technical
processing delays and unavailable dependencies.

#### 2.3.7 Bank ACK, Network ACK and settlement confirmation

![PAY-07 — Acknowledgement boundaries](assets/architecture/03-payments/PAY-07-acknowledgement-boundaries.svg)

| Event | Sender | Receiver | Meaning |
|---|---|---|---|
| Bank ACK | Bank | Customer | Payment durably accepted for processing |
| Network ACK | External network | Bank | Instruction received and accepted by the network |
| Settlement confirmation | External network | Bank | Authoritative external settlement outcome |
| Completion confirmation | Bank | Customer | External success and internal accounting confirmed |

A Network ACK does not establish settlement. A Bank ACK does not
establish external submission or completion.

For normal synchronous GMT, the customer may receive the completed
outcome directly rather than an intermediate Bank ACK.

#### 2.3.8 Financial commitment and compensation

![PAY-08 — Financial posting and outcome resolution](assets/architecture/03-payments/PAY-08-financial-posting-flow.svg)

| Financial stage | Customer funds | Internal accounting |
|---|---|---|
| Reservation | Available balance reduced | Reservation recorded |
| Debit commitment | Customer debit posted | Product clearing credited; reservation consumed |
| External submission | Debit remains posted | No duplicate customer debit |
| Network ACK | No additional debit | No additional settlement posting |
| Confirmed settlement | Debit remains posted | Settlement accounting completed |
| Confirmed rejection | Compensating credit as applicable | Clearing obligation reversed |
| Unknown outcome | Debit retained | Verification and reconciliation pending |

Compensation creates a new linked accounting entry rather than
deleting or modifying the original financial posting.

An uncommitted reservation may be released after confirmed failure.
A committed debit requires the appropriate compensating entry.

Fee refund and recognition rules remain subject to product-specific
policy. Detailed ledger and currency accounting appear in Section 2.4.

##### CY-09 — Financial protection during containment

![CY-09 — Financial protection during containment](assets/architecture/cybersecurity/CY-09.svg)

Never reverse indiscriminately. Confirmed unsuccessful payments permit authorized idempotent compensation; unknown outcome retains debit and prevents automatic resend; confirmed success completes settlement accounting. Suspected unauthorized postings require evidence and investigation.

#### 2.3.9 Common transaction lifecycle

Containment preserves financial state: before reservation reject or suspend; after reservation preserve until authoritative determination; after debit preserve submission intent; unknown outcome requires verification, not resend or refund; confirmed failure permits authorized idempotent compensation; confirmed success completes accounting. Suspected unauthorized postings require investigation.


![PAY-09 — Common transaction state model](assets/architecture/03-payments/PAY-09-transaction-lifecycle.svg)

| State | Meaning |
|---|---|
| Initiated | Transaction identity established |
| Validating | Request, funds and pricing checks in progress |
| Screening | Required compliance and fraud checks in progress |
| Under review | Additional authorized assessment required |
| Funds reserved | Authoritative funds reservation established |
| Accepted | Financial commitment and durable processing intent confirmed |
| Processing | Submission, settlement or accounting in progress |
| Pending | Processing deferred or outcome unresolved |
| Completed | External success and internal accounting confirmed |
| Rejected | Definitive business rejection |
| Failed | Definitive unsuccessful outcome with required funds resolution |

| Pending reason | Meaning |
|---|---|
| AWAITING_SUBMISSION | Durable instruction awaiting external submission |
| AWAITING_SETTLEMENT_WINDOW | Waiting for an eligible settlement window |
| AWAITING_SETTLEMENT | External settlement outcome outstanding |
| DOWNSTREAM_UNAVAILABLE | Required dependency unavailable |
| RETRY_SCHEDULED | Controlled retry awaiting execution |
| OUTCOME_UNKNOWN | Authoritative operation outcome uncertain |
| RECONCILIATION_REQUIRED | Financial or processing discrepancy requires verification |
| MANUAL_INTERVENTION_REQUIRED | Authorized operational action required |

State transitions are guarded by screening evidence, financial
commitment status, operation identity and authoritative outcomes.

A pre-commitment pending payment may return to validation.
A committed payment resumes its existing processing operation and
must not restart the debit or create a second transaction.

#### 2.3.10 Screening failure and business rejection

![PAY-10 — Screening failure and review paths](assets/architecture/03-payments/PAY-10-screening-failure.svg)

| Outcome | Response |
|---|---|
| Compliance rejection | Stop processing and persist decision |
| Fraud rejection | Stop processing and persist decision |
| Review required | Hold for authorized assessment |
| Required screening unavailable | Hold until required controls can be completed |
| Screening successful | Continue to atomic funds reservation |

Business rejections are not automatically retried.

Business rejection metrics remain distinguishable from technical
failure metrics and availability measurements.

#### 2.3.11 Unknown external outcomes

![PAY-11 — External outcome verification and recovery](assets/architecture/03-payments/PAY-11-unknown-external-outcome.svg)

A timeout does not establish whether an external instruction was
accepted, rejected or settled.

The original instruction reference must be used to obtain the
authoritative outcome.

| Verified outcome | Recovery |
|---|---|
| Settled | Complete or verify internal settlement accounting |
| Definitively rejected | Execute required compensation |
| Definitively absent | Evaluate safe resubmission using the same instruction identity |
| Unknown | Retain debit and continue investigation |

No blind external resubmission or refund is permitted while the
original instruction outcome remains uncertain.

#### 2.3.12 External success with incomplete internal accounting

![PAY-12 — Internal accounting recovery](assets/architecture/03-payments/PAY-12-accounting-recovery.svg)

External settlement success and internal accounting success are
separate conditions.

If the external network confirms settlement but internal accounting
fails or remains uncertain, the payment remains pending recovery.

The owning service verifies the existing ledger operation and
completes the missing accounting idempotently.

The payment is not resubmitted externally and the customer is not
refunded merely because internal accounting failed.

#### 2.3.13 Retry ownership and retry budgets

![PAY-13 — Retry ownership and recovery transition](assets/architecture/03-payments/PAY-13-retry-ownership.svg)

| Layer | Retry responsibility |
|---|---|
| Customer client | Reuse original idempotency key |
| API Gateway | No automatic payment submission retry |
| Product service | Own bounded synchronous dependency retries |
| Asynchronous consumer | Own retries after durable recovery handoff |
| Ledger | Enforce idempotent financial operations |
| External network | Enforce idempotent instruction processing |
| Reconciliation | Verify uncertain outcomes and coordinate recovery |

Each operation has one retry owner at a time.

Propagate transaction ID, operation ID, retry context and remaining
timeout budget across applicable service calls.

Disable nested automatic retries that would amplify downstream load.

| Budget | Purpose |
|---|---|
| Synchronous retry budget | Bound request latency and dependency load |
| Asynchronous retry budget | Bound deferred processing attempts |
| Business deadline | Bound customer commitment and outstanding exposure |

Use capped exponential backoff with jitter for eligible transient
failures.

Synchronous retry exhaustion may transition to durable asynchronous
recovery only when permitted by product policy.

The synchronous owner relinquishes retry ownership after durable
handoff. Concurrent recovery and reconciliation execution for the
same operation is prevented through coordination and idempotency.

Exact retry counts, timeouts and backoff intervals remain subject
to performance and resilience validation.

Retry amplification is explicitly validated under RS-02.

#### 2.3.14 Durable messaging and product isolation

![PAY-14 — Product-specific durable messaging](assets/architecture/03-payments/PAY-14-durable-messaging.svg)

GMT and Wire use separate logical queues, consumer groups, retry
budgets and processing limits within the shared messaging platform.

| Message category | Responsibility |
|---|---|
| Submission | Deliver accepted payment instructions |
| Outcome | Deliver authoritative external outcomes |
| Recovery | Resume incomplete processing |
| Retry | Schedule eligible transient-failure recovery |
| Reconciliation | Trigger outcome and financial verification |
| Dead-letter | Isolate exhausted or non-recoverable technical instructions |

The diagram illustrates submission, retry and dead-letter paths.
Outcome and reconciliation channels follow the same product isolation
and durable-processing principles.

Transactional outbox and idempotent consumer processing protect
against interrupted publication and duplicate delivery.

A shared messaging platform remains a common infrastructure dependency.
Logical queue separation alone does not eliminate platform-level
failure or resource contention.

Durability and failover configuration are defined in Section 2.4
and validated against the zero-RPO requirements.

#### 2.3.15 Dead-letter handling and controlled replay

![PAY-15 — Authorized recovery and replay](assets/architecture/03-payments/PAY-15-controlled-replay.svg)

Exhausted technical retries or non-recoverable processing errors
may result in dead-letter handling.

A legitimate business rejection is not a dead-letter event.

| Operational step | Required evidence |
|---|---|
| Detect | Alert, transaction ID and failure reason |
| Investigate | Attempt history, logs, traces and current financial state |
| Assess exposure | Outstanding count, value, age and customer impact |
| Verify | Authoritative financial and external outcomes |
| Authorize | Operator identity, permitted action and justification |
| Replay | Original transaction and operation identities |
| Validate | Processing outcome, accounting and integrity |
| Close | Recovery evidence and audit history |

Operators cannot directly alter customer balances, bypass mandatory
screening or force an uncertain payment into a completed state.

#### 2.3.16 Interaction model

| Interaction | Mode |
|---|---|
| Customer authentication | Synchronous direct CIAM request |
| Customer banking API | Synchronous request and response |
| Gateway to product service | Synchronous |
| Product to Ledger | Synchronous financial operation |
| Product to FX | Synchronous quote validation |
| Product to Compliance and Fraud | Synchronous required screening |
| GMT external submission | Hybrid synchronous and durable asynchronous |
| Wire external submission | Asynchronous |
| External settlement outcomes | Product-specific response or asynchronous delivery |
| Reconciliation triggers | Asynchronous or authorized on-demand |
| Telemetry export | Asynchronous and bounded |
| Operational recovery | Authorized command with independently tracked outcome |

#### 2.3.17 Payment integrity controls

| Control | Architectural enforcement |
|---|---|
| No duplicate debit | Stable operation identity and authoritative ledger uniqueness |
| No negative available balance | Atomic reservation and funds recheck |
| No screening bypass | Mandatory successful applicable screening |
| No premature completion | External outcome plus internal accounting confirmation |
| No lost accepted payment | Durable acceptance and recoverable processing intent |
| No blind retry | Outcome verification before uncertain resubmission |
| No unaudited compensation | Linked durable compensating posting |
| No unsafe manual recovery | Authorized service-owned recovery APIs |

#### 2.3.18 Requirements alignment

**PA-001 — Financial lifecycle requirements alignment**

The approved architecture refines the funds-management lifecycle
to reservation, durable customer debit, product clearing, external
submission and settlement accounting.

Confirmed unsuccessful committed payments require compensating
entries rather than simple reservation release.

PA-001 was completed in PLN-002 v1.1 per Program Owner confirmation; verify the published baseline before closing the governance record.

PLN-002 remains unchanged by this document-generation activity.



### 2.4 Data Architecture & Financial Integrity

[Detailed architecture reference](assets/architecture/04-data/data-design-reference.md)

#### 2.4.1 Database ownership and persistence boundaries

![DATA-01 — Service-owned database architecture](assets/architecture/04-data/DATA-01-service-data-ownership.svg)

Each stateful banking service owns its logical database and controls
access through its application interfaces.

| Service | Authoritative data ownership |
|---|---|
| API Gateway | No dedicated relational database |
| CIAM | Identities, credentials and sessions |
| GMT | GMT transactions, lifecycle and processing instructions |
| Wire | Wire transactions, lifecycle and settlement instructions |
| Account and Ledger | Accounts, balances, reservations and financial postings |
| Compliance | Rules, screening decisions and evidence |
| Fraud and Risk | Risk profiles, velocity history and decisions |
| FX and Pricing | Rates, quotes, pricing and fees |
| Reconciliation | Discrepancies, recovery cases and assurance evidence |
| GMT Network Simulator | External GMT instructions and outcomes |
| Wire Network Simulator | External Wire instructions and settlement outcomes |

The initial database topology consists of ten dedicated PostgreSQL
primary instances and ten service-owned logical databases.

The Ledger receives the first dedicated replica. The critical-data
replication target extends this baseline as defined in Section 2.4.6.

Cross-service database queries and direct modification of another
service's records are prohibited.

**Execution design refinement — DEC-016 (December 14, 2026)**

Each service-owned PostgreSQL instance is assigned a dedicated
logical data network. Only its owning application service and
explicitly authorized infrastructure components may attach to it.

Database authentication and authorization remain mandatory.
Network isolation provides an additional independent security
control against unauthorized direct database access.


Redis supports rate limiting and eligible risk acceleration.
It does not replace authoritative financial or screening records.

Operational control, availability and change-history persistence
require additional allocation during implementation planning.

##### Account and Ledger logical data model

![DATA-02 — Account and Ledger ERD](assets/architecture/04-data/DATA-02-ledger-erd.svg)

| Entity | Responsibility |
|---|---|
| Account | Customer or internal accounting account identity |
| Account balance | Authoritative posted, reserved and available balance |
| Reservation | Temporary funds commitment against a payment |
| Journal entry | Immutable financial operation |
| Journal line | Debit or credit against an accounting account |
| Outbox event | Durable financial event awaiting publication |

Financial journal entries are append-only.

Compensating entries reference the original posting. They do not
overwrite the original financial history.

Balance updates, reservation changes and applicable journal entries
are committed within the same authoritative database transaction.

The ERD represents a logical design. Physical constraints, indexes,
decimal precision and database migrations are implementation details.

##### Product transaction logical data model

![DATA-03A — Payment records and references](assets/architecture/04-data/DATA-03A-payment-records-erd.svg)

![DATA-03B — Payment processing and durable messaging](assets/architecture/04-data/DATA-03B-payment-processing-erd.svg)

The PAYMENT entity in Part B refers to the same product-owned entity shown in Part A. Only its primary key is repeated for clarity. The logical model applies independently to the GMT and Wire databases.

GMT and Wire maintain independent physical transaction stores
using common logical lifecycle concepts.

Customer, account, quote, screening and ledger references identify
records owned by other services.

These external references are not cross-database foreign keys.

The product database enforces composite uniqueness for customer
identity and idempotency key within its defined request scope.

Wire settlement-specific fields and GMT processing-specific fields
extend the common logical model.

#### 2.4.2 Ledger, clearing and currency accounting

![DATA-04 — Shared ledger and product-specific clearing](assets/architecture/04-data/DATA-04-clearing-account-structure.svg)

The Account and Ledger Service maintains one authoritative customer
balance across GMT and Wire.

Each product has separate clearing and settlement accounting
structures within the shared ledger.

This supports product-specific reconciliation without creating
independent customer balance authorities.

##### Financial posting lifecycle

![DATA-05 — Financial commitment and settlement accounting](assets/architecture/04-data/DATA-05-financial-posting-lifecycle.svg)

The accounting view abstracts atomic reservation consumption and durable submission intent; both are mandatory before external submission as specified in the payment flows.

| Event | Debit | Credit |
|---|---|---|
| Funds reservation | No journal posting | No journal posting |
| Customer debit commitment | Customer liability | Product clearing |
| External submission | No additional posting | No additional posting |
| Network ACK | No additional posting | No additional posting |
| Confirmed settlement | Product clearing | Settlement asset |
| Confirmed unsuccessful payment | Product clearing | Customer liability |

The table illustrates principal accounting for a same-currency
payment. FX and fee accounting introduce additional balanced entries.

A reservation reduces available funds without creating a completed
customer debit.

Debit commitment consumes the reservation atomically and establishes
the relevant clearing obligation.

External submission is prohibited until the financial commitment
has been confirmed.

An unknown external outcome retains the committed debit until
authoritative verification establishes the appropriate next action.

##### Illustrative cross-currency accounting

![DATA-06 — Illustrative currency-specific accounting](assets/architecture/04-data/DATA-06-fx-accounting.svg)

The diagram illustrates one logical accounting model for a GMT
payment of CAD 5,000 at a confirmed CAD/USD rate of 0.72.

The destination amount is USD 3,600.

Each currency book is balanced independently through the appropriate
clearing, FX position and settlement accounts.

A CAD debit cannot be directly balanced against a USD credit.

The illustrated account names and posting decomposition are logical
design representations, not a finalized bank chart of accounts.

| Illustrative payment | GMT | Wire |
|---|---:|---:|
| Source principal | CAD 5,000 | CAD 5,000 |
| Confirmed FX rate | 0.72 | 0.73 |
| Fee | CAD 0 | CAD 30 |
| Total customer debit | CAD 5,000 | CAD 5,030 |
| Destination amount | USD 3,600 | USD 3,650 |

All values are synthetic examples, not production pricing.

The confirmed rate is fixed after financial commitment.

The initial reservation covers the principal and applicable fees.

##### Fee and compensation policy

| Failure condition | Proposed financial treatment |
|---|---|
| Failure before internal financial commitment | Release any applicable reservation |
| Confirmed internal failure before external submission | Full principal and fee compensation proposed |
| Definitive external rejection | Return principal, subject to applicable fee policy |
| Confirmed pre-submission cancellation | Principal returned, fee policy applicable |
| Scheduled settlement delay | No automatic refund |
| Unknown external outcome | No compensation until authoritative verification |

Exact fee recognition and refund rules remain open for product
policy confirmation.

#### 2.4.3 Concurrent funds reservation

![DATA-07 — Cross-product concurrent funds reservation](assets/architecture/04-data/DATA-07-concurrent-funds-reservation.svg)

The Ledger serializes conflicting funds reservations against the
same authoritative customer account.

The diagram uses an illustrative available balance of CAD 1,000.

GMT requests CAD 700 and Wire requests CAD 600 concurrently.
GMT acquires the account lock first and successfully reserves funds.

Wire subsequently rechecks the remaining CAD 300 and receives
an insufficient-funds result.

| Control | Design |
|---|---|
| Locking | PostgreSQL row-level locking using SELECT FOR UPDATE |
| Funds validation | Recheck authoritative available balance while locked |
| Transaction duration | Short and bounded |
| External dependency calls | Prohibited inside the account-lock transaction |
| Lock contention | Bounded wait and controlled retry |
| Duplicate reservation | Stable reservation identity and uniqueness enforcement |
| Lock timeout | Technical outcome, not insufficient-funds rejection |

The first successfully committed reservation wins.

SKIP LOCKED is not used to bypass the authoritative account
funds check.

The reservation operation must remain correct when GMT and Wire
requests arrive simultaneously across multiple service instances.

Monitor lock wait duration, transaction duration, contention,
timeouts and database connection-pool saturation.

Validate the effect of contention on GMT and Wire latency targets.

#### 2.4.4 Transactional outbox and durable event processing

##### Ledger transaction and event publication

![DATA-08 — Ledger transactional outbox](assets/architecture/04-data/DATA-08-ledger-outbox.svg)

The following changes are committed atomically within the Ledger DB:

- Customer debit and product clearing credit.
- Reservation consumption.
- Financial journal and balance updates.
- Durable outbox event.

A successful financial response is returned only after the required
database durability condition is satisfied.

The outbox publisher independently publishes committed events
to the messaging platform.

The publication marker is updated only after the required messaging
durability acknowledgement.

If publication succeeds but updating the publication marker fails,
the event may be published again using the same event identity.

##### Consumer transaction and duplicate protection

![DATA-09 — Idempotent consumer processing](assets/architecture/04-data/DATA-09-consumer-idempotency.svg)

The product consumer records the incoming event identity, updates
the applicable transaction state and persists subsequent processing
intent within one local database transaction.

The consumer acknowledges the message only after durable commit.

| Failure boundary | Recovery behaviour |
|---|---|
| Ledger commit succeeds but response is lost | Query original financial operation |
| Ledger commits before product state is updated | Recover through durable event and operation verification |
| Outbox publication fails | Retry the same event |
| Event is published twice | Consumer inbox deduplicates event identity |
| Consumer fails before local commit | Redeliver and process safely |
| Consumer commits before message acknowledgement | Redeliver and recognize existing inbox record |
| Product submission is interrupted | Recover durable processing intent |

The Ledger does not orchestrate external payment submission.

The product service owns its payment lifecycle and external
submission responsibility.

Transactional outbox provides atomic local persistence and
recoverable publication. It does not create a distributed
transaction across the Ledger, product database and external network.

End-to-end financial correctness depends on stable operation
identities, idempotent processing and reconciliation.

#### 2.4.5 Idempotency and authoritative operation identity

![DATA-10 — Customer payment idempotency](assets/architecture/04-data/DATA-10-payment-idempotency.svg)

The customer client generates an idempotency key before initial
payment submission and reuses that key for retries.

The Gateway rejects applicable payment requests without the
required key.

The product service atomically registers the key and request
identity in its authoritative database.

| Request condition | Behaviour |
|---|---|
| New customer and key combination | Establish a new transaction |
| Existing key with identical payload | Return existing transaction identity and current status |
| Existing key with different payload | Reject the conflicting request |
| Original transaction still processing | Return current processing status |
| Database outcome uncertain | Verify original key before creating another transaction |

##### Identity boundaries

| Operation | Stable identity |
|---|---|
| Customer payment | Customer identity and idempotency key |
| Product transaction | Transaction ID |
| Funds reservation | Reservation ID |
| Ledger debit | Financial operation ID |
| Outbox publication | Event ID |
| Consumer processing | Consumer identity and event ID |
| External submission | External instruction reference |
| Settlement accounting | Settlement operation ID |
| Compensation | Compensation operation ID linked to original posting |

Authoritative uniqueness is enforced by the owning persistent
database.

Redis may accelerate eligible duplicate checks but cannot be the
sole authority for financial idempotency.

Idempotency records must survive applicable database failover
and remain available for the required payment recovery lifecycle.

The same financial operation must not be executed again merely
because its original response was lost.

#### 2.4.6 Database replication, durability and failover

Protected recovery: restrict affected writes, verify a trusted backup point, restore in isolation, reconstruct acknowledged transactions from independently trusted evidence, reconcile financial and security integrity, and obtain independent authorization before enabling writes. Failed or unknown mandatory checks block recovery.


##### Critical-data replication

![DATA-11 — Critical database replication model](assets/architecture/04-data/DATA-11-critical-data-replication.svg)

PostgreSQL replication protects selected critical data stores
against simulated database and regional failure.

The initial implementation establishes Ledger replication first.

The target architecture proposes synchronous replication for
seven critical banking and network data stores.

| Data store | Proposed replication treatment |
|---|---|
| Account and Ledger | Synchronous replica |
| GMT | Synchronous replica |
| Wire | Synchronous replica |
| Compliance | Synchronous replica |
| Fraud and Risk | Synchronous replica |
| GMT Network | Synchronous replica |
| Wire Network | Synchronous replica |
| CIAM | Subject to identity and recovery requirements |
| FX and Pricing | Subject to committed quote and recovery requirements |
| Reconciliation | Subject to recovery and evidence durability requirements |

| Database topology | Instances |
|---|---:|
| Dedicated primary instances | 10 |
| Initial dedicated Ledger replica | 1 |
| Initial total | 11 |
| Target critical replicas | 7 |
| Target total | 17 |

The target count replaces the initial single-replica topology.
It does not add seven replicas on top of the initial replica.

The proposed synchronous durability policy requires the primary
and an eligible synchronous standby to durably persist the
required WAL before acknowledging protected commits.

Durable WAL acknowledgement is distinct from replay completion.
Read routing and promotion must account for replay readiness.

If the required durability condition cannot be maintained,
affected protected writes must not silently fall back to
an unsafe acknowledgement policy.

##### Controlled database failover

![DATA-12 — Database failover and write safety](assets/architecture/04-data/DATA-12-database-failover.svg)

| Stage | Required control |
|---|---|
| Detect | Confirm primary failure or unsafe operating condition |
| Contain | Suspend affected unsafe writes |
| Assess | Validate replica health, durability and consistency |
| Fence | Prevent former primary from accepting conflicting writes |
| Promote | Promote only an eligible standby |
| Reconnect | Validate application database connectivity |
| Restore | Resume eligible operations |
| Reconcile | Verify interrupted and uncertain financial operations |
| Assure | Validate technical and business recovery independently |

The system must not promote an unsafe or stale replica solely
to satisfy the technical recovery-time objective.

Replication lag, WAL receipt, WAL replay, synchronous standby
availability and fencing status must be observable.

All regional database instances operate on the same physical host.

This demonstrates logical database and regional recovery, not
physical-site disaster recovery or host-loss protection.

##### Durability validation obligations

| Data category | Required recovery point |
|---|---|
| Acknowledged balances and ledger postings | Zero loss |
| Accepted payments and reservations | Zero loss |
| Required screening evidence | Zero loss |
| Durable processing messages | Zero loss |
| Operational recovery audit | Zero loss |
| Telemetry | Up to 30 seconds |

The proposed seven-replica topology alone does not establish
zero RPO across every required data category.

Durable messaging, operational audit persistence, critical
records in non-replicated stores and post-promotion write
durability require explicit implementation validation.

No approved recovery-point requirement is relaxed by this
architecture document.

##### CY-12 — Protected database recovery

![CY-12 — Protected database recovery](assets/architecture/cybersecurity/CY-12.svg)

Replication may propagate corruption. Restrict backup access separately; verify integrity and trusted recovery point. Reconstruct acknowledged transactions using independently trusted evidence before writes. If reconstruction cannot be verified, block recovery. Same host cannot demonstrate physical-host compromise recovery.

#### 2.4.7 Financial reconciliation and discrepancy recovery

![DATA-13 — Reconciliation data flow](assets/architecture/04-data/DATA-13-reconciliation-data-flow.svg)

The Reconciliation Service independently compares authoritative
product, Ledger and external network records.

It accesses those records through service-owned APIs rather than
direct cross-database queries.

GMT and Wire maintain separate reconciliation workloads and
product-specific recovery contexts.

##### Reconciliation modes

| Mode | Purpose |
|---|---|
| Event-driven | Verify relevant financial and processing events |
| Scheduled | Identify aged, incomplete or inconsistent transactions |
| End-of-cycle | Validate GMT accounting and Wire settlement cycles |
| On-demand | Support authorized operational investigation |
| Post-recovery | Verify integrity following failure or failover |

##### Discrepancy classification

| Discrepancy | Recovery action |
|---|---|
| Debit committed, submission incomplete | Verify external absence before resuming submission |
| External settlement confirmed, internal accounting incomplete | Recover settlement accounting |
| External rejection confirmed, debit retained | Execute applicable compensation |
| External outcome unknown | Continue authoritative verification |
| Duplicate financial posting detected | Raise critical integrity incident |
| Unexplained balance discrepancy | Restrict affected unsafe operations and investigate |
| Transaction status inconsistent with financial records | Correct lifecycle through owning-service recovery |

Reconciliation identifies discrepancies and coordinates recovery.

The owning service executes authorized financial or transaction
state changes using stable operation identities.

Reconciliation cannot directly adjust customer balances or
bypass product and Ledger integrity controls.

Unresolved discrepancies remain visible in Recovery and Assurance
until the required evidence establishes resolution.

#### 2.4.8 Data retention and lifecycle management

![DATA-14 — Data retention and evidence protection](assets/architecture/04-data/DATA-14-retention-lifecycle.svg)

| Record category | Retention policy |
|---|---|
| Financial journal and balance history | Program lifecycle |
| Payment and settlement records | Program lifecycle |
| Screening and decision evidence | Program lifecycle |
| Financial idempotency records | Program lifecycle |
| Security and operational audit | Program lifecycle |
| Incident and experiment evidence | Program lifecycle |
| Published outbox records | 7 days, subject to safe cleanup |
| Raw metrics, logs and traces | 7 days |
| Aggregated metrics | At least 1 year |

Financial and operational audit records remain protected from
routine telemetry cleanup.

Unpublished outbox records, unresolved transactions, outstanding
reconciliation cases and records required for active investigations
must not be removed by routine retention jobs.

Required incident, experiment and recovery evidence must be
preserved independently of raw telemetry expiry.

Retention policies are simulation-program design decisions,
not assertions of regulatory retention compliance.

##### Architecture validation register

| Reference | Outstanding validation |
|---|---|
| DATA-V01 | Concurrent GMT and Wire funds reservation |
| DATA-V02 | Atomic journal, balance, reservation and outbox persistence |
| DATA-V03 | Duplicate delivery and interrupted consumer processing |
| DATA-V04 | Idempotency preservation across database failover |
| DATA-V05 | Critical synchronous replication and fencing |
| DATA-V06 | Durable messaging and operational audit zero RPO |
| DATA-V07 | Currency accounting and fee-policy confirmation |
| DATA-V08 | Financial reconciliation and discrepancy recovery |
| DATA-V09 | Safe retention and protected evidence |
| DATA-V10 | Database memory, connection and replication feasibility |

These validation obligations feed the Integrated Test Strategy
and the Integrated Program Plan.

PA-001 financial lifecycle alignment completed; publication verification remains a governance check.



### 2.5 Infrastructure & Deployment Topology

#### 2.5.1 Active-passive regional architecture

![INFRA-01 — Active-passive regional deployment topology](assets/architecture/05-infrastructure/INFRA-01-regional-topology.svg)

The banking platform operates across two logically isolated
simulated regions using an active-passive warm-standby model.

| Infrastructure component | Deployment responsibility |
|---|---|
| Global Traffic Router | Regional traffic selection and failover |
| Regional Load Balancer | Distribution across healthy regional gateways |
| API Gateway | Authentication, admission control and API routing |
| Internal Load Balancer | Distribution across healthy banking instances |
| Banking services | Independent application and domain processing |
| Primary data stores | Authoritative writes and persistence |
| Standby replicas | Eligible critical-data recovery |
| Operational Control | Coordinated scaling, failover and recovery |

Region A normally serves customer banking traffic.

Region B maintains warm application capacity and eligible
critical-data replicas.

Standby services must not independently establish conflicting
write authority.

Selected banking services and gateway components support
multiple instances. The initial instance allocation and
resource estimates are defined in Section 2.11.

CIAM uses its separately secured authentication endpoint.
Its request path is detailed in Section 2.5.2.

External network simulators remain independent of the bank's
simulated regional application boundaries.

The global router, shared messaging platform, external
simulators and shared operational components remain potential
common failure dependencies.

##### Physical simulation boundary

| Capability | Simulation treatment |
|---|---|
| Regional application isolation | Separate logical deployment groups |
| Regional networking | Docker network segmentation |
| Database replication | Separate PostgreSQL instances |
| Application failover | Actual service and routing changes |
| Regional outage | Controlled isolation of regional resources |
| Physical-site disaster recovery | Not represented |
| Physical host failure tolerance | Not represented |

Both regions run on the same physical Mac using Docker Compose.

The architecture demonstrates regional recovery mechanisms
without claiming independent physical failure domains.

#### 2.5.2 Network architecture and trust boundaries

Targeted containment requires removal from routing, inbound and outbound isolation, scoped credential revocation and termination of existing connections. Independently verify containment and remaining capacity. EV-017 validates the Compose mechanism; no unrestricted Docker socket.


##### Customer-facing network

![INFRA-02 — Customer-facing network and security zones](assets/architecture/05-infrastructure/INFRA-02-customer-network-zones.svg)

| Zone | Components |
|---|---|
| Customer-facing DMZ | Edge protection, secured CIAM endpoint and global router |
| Private application network | CIAM, regional balancers, gateways and banking services |
| Restricted data network | Service-owned databases, Redis and durable messaging |
| Management network | Authorized operational and recovery interfaces |
| External integration DMZ | Controlled external payment communication |

Customer authentication follows the secured CIAM path.

Authenticated banking requests follow the global routing,
regional load-balancing and API Gateway path.

Application network policies restrict communication to
authorized services and interfaces.

Data-store access is restricted to owning services and
explicitly authorized infrastructure operations.

**Service-level microsegmentation — DEC-016**

![INFRA-02A — Service-specific database network isolation](assets/architecture/05-infrastructure/INFRA-02A-service-data-isolation.svg)


The restricted data zone is subdivided into dedicated
service-specific data networks.

- Dedicated networks for ten primary database instances.
- Dedicated networks for seven target replica instances.
- No direct cross-service database connectivity.
- No published database ports to the host.
- Explicitly controlled replication and management paths.
- Independent logical networks for each deployment environment.

The network design applies least privilege and defense in depth
to reduce lateral movement and contain the security blast radius.

Representative network isolation was validated under WBS-001.02.
Full database, replication and operational security assurance
remain subject to subsequent implementation and testing.

Validation evidence:
[WBS-001.02](../03-execution/evidence/WBS-001.02-validation.txt).


The network diagram represents logical security boundaries.
Docker network segmentation and proxy configuration implement
the applicable local controls.

Enterprise-scale DDoS protection and physical firewall
appliances are represented as simulated architectural controls.

##### External payment integration boundary

![INFRA-03 — External payment integration trust boundary](assets/architecture/05-infrastructure/INFRA-03-external-network-boundary.svg)

GMT and Wire use separate logical external integration paths.

Product-specific integration adapters belong to the owning
banking services. They are not additional independently
deployed domain services.

| Integration control | Design |
|---|---|
| Outbound communication | Controlled egress through authorized endpoints |
| Inbound communication | Secured product-specific receiving interfaces |
| Transport protection | TLS and applicable mutual TLS |
| Service authentication | Scoped credentials and service identity |
| Network restrictions | Allowlisted destinations and permitted ports |
| Data access | No direct external access to banking databases |
| Outcome processing | Authenticated and idempotent product-owned processing |

External network simulators operate outside the bank's
logical trust boundary and maintain independent authoritative
instruction and outcome records.

External communication must not bypass product validation,
financial commitment or reconciliation controls.

Detailed certificate, credential and authorization controls
are defined in Section 2.9.

##### Management and operational network

![INFRA-04 — Restricted operational management network](assets/architecture/05-infrastructure/INFRA-04-management-network.svg)

Operational users authenticate through the workforce identity
domain and access the Resilience Command Centre.

The Command Centre invokes authorized Operational Control
interfaces rather than directly modifying infrastructure.

Operational Control validates authorization, action eligibility,
readiness, concurrency and applicable safety policies.

| Management action | Execution boundary |
|---|---|
| Traffic steering | Authorized routing adapter |
| Application scaling | Restricted runtime interface |
| Database failover | Controlled promotion and fencing interface |
| Consumer scaling | Authorized consumer-management interface |
| Recovery | Owning-service recovery interface |
| Operational audit | Durable action history |

The management network is separate from customer banking ingress.

Observability supplies operational signals without becoming
a synchronous banking dependency.

Loss of the Command Centre does not inherently interrupt
normal banking processing.

Unsafe recovery actions remain blocked when required
authorization or readiness evidence is unavailable.

##### CY-02 — Trust boundaries

![CY-02 — Trust boundaries](assets/architecture/cybersecurity/CY-02.svg)

Explicit ingress and egress authorization; no implicit trust between regions or services. Management access is isolated; simulators have no direct banking database access.

##### CY-08 — Compromised instance isolation

![CY-08 — Compromised instance isolation](assets/architecture/cybersecurity/CY-08.svg)

Target request, identity, instance, service, region or shared control plane as appropriate. Restrict DB and messaging access; preserve evidence before destructive remediation without delaying urgent containment. Independently verify isolation and remaining capacity.

#### 2.5.3 Horizontal scaling and capacity management

##### Application instance scaling

![INFRA-05 — Horizontal banking service scaling](assets/architecture/05-infrastructure/INFRA-05-horizontal-scaling.svg)

Stateless banking services and gateways support independent
horizontal scaling.

Additional instances use the same authoritative service-owned
data store and enforce the same financial integrity controls.

New instances receive traffic only after applicable readiness
checks and successful load-balancer registration.

Scaling does not create additional customer balances,
independent payment authorities or additional rate-limit quotas.

##### Scaling control loop

![INFRA-06 — Scaling policy and capacity validation](assets/architecture/05-infrastructure/INFRA-06-scaling-control-loop.svg)

| Scaling target | Primary decision signals |
|---|---|
| API Gateway | Admitted traffic, latency and resource saturation |
| GMT Service | Payment demand, latency and concurrency |
| Wire Service | Acceptance demand and processing pressure |
| Shared domain services | Dependency demand, latency and saturation |
| Asynchronous consumers | Queue depth, age, arrival and processing rates |
| Standby application capacity | Projected failover demand and readiness |
| PostgreSQL | Resource saturation, connection pressure and replication health |

Database capacity is managed through resource allocation,
connection management and replication rather than uncontrolled
horizontal write scaling.

The Operational Control Service supports deterministic
automatic scaling and authorized manual scaling.

| Scaling safeguard | Required behaviour |
|---|---|
| Minimum and maximum instances | Enforce configured capacity boundaries |
| Readiness | Register only healthy and eligible instances |
| Downstream capacity | Validate before increasing upstream pressure |
| Scale-in | Drain eligible in-flight operations |
| Consumer scale-in | Preserve durable processing and message ownership |
| Cooldown | Prevent repeated scaling oscillation |
| Manual override | Authorized, bounded and auditable |
| Standby pre-scaling | Establish required capacity before traffic migration |

If downstream capacity is insufficient, apply appropriate
admission control, backpressure or load shedding instead of
blindly adding upstream instances.

Exact scaling thresholds, cooldowns and instance limits
remain subject to capacity and performance validation.

#### 2.5.4 Regional readiness and recovery orchestration

##### Continuous regional readiness

![INFRA-07 — Standby regional readiness assessment](assets/architecture/05-infrastructure/INFRA-07-regional-readiness.svg)

Regional readiness is continuously assessed independently
of an active failover event.

A fresh preflight assessment is required before executing
a regional traffic or write-authority transition.

| Readiness dimension | Required evidence |
|---|---|
| Application health | Eligible service instances and dependencies |
| Data durability | Required committed data available |
| Replication consistency | WAL receipt, replay and promotion eligibility |
| Write safety | Former primary fencing capability |
| Capacity | Sufficient resources for projected traffic |
| Messaging | Durable processing and consumer readiness |
| External connectivity | Required payment network interfaces available |
| Identity | Authentication and token-validation readiness |
| Security | Valid certificates, credentials and network controls |
| Recovery | Required operational and reconciliation interfaces |

A green infrastructure health indicator is insufficient
to establish regional readiness.

Missing or stale evidence produces an unknown readiness
condition rather than an assumed healthy state.

Unsafe data consistency, security or write-authority
conditions block affected failover actions.

Insufficient capacity may trigger pre-scaling or evaluation
of selective workload migration.

##### Regional failover sequence

![INFRA-08 — Regional failover orchestration](assets/architecture/05-infrastructure/INFRA-08-regional-failover-sequence.svg)

Regional failover may be initiated automatically when
configured policy permits, or through an authorized
operator action.

| Step | Required action |
|---|---|
| 1 | Detect and confirm the regional failure |
| 2 | Contain affected traffic and suspend unsafe writes |
| 3 | Perform a fresh standby readiness assessment |
| 4 | Confirm fencing of affected former write authorities |
| 5 | Promote eligible data stores |
| 6 | Revalidate application and dependency readiness |
| 7 | Redirect eligible traffic |
| 8 | Validate technical recovery |
| 9 | Validate business recovery and financial integrity |

Fencing must be independently confirmed before promoting
a conflicting write authority.

The fencing acknowledgement in the sequence diagram
represents verified infrastructure evidence, not a requirement
for an unavailable regional application to respond.

If fencing cannot be established, promotion remains blocked.

If a promoted region cannot maintain the required durability
policy, protected writes must remain restricted until a safe
durability condition is established.

The regional recovery-time target does not override
financial integrity or security requirements.

##### Selective regional routing

![INFRA-09 — Selective regional workload migration](assets/architecture/05-infrastructure/INFRA-09-selective-regional-routing.svg)

Regional traffic restoration may be performed selectively
when the standby cannot safely accommodate all workloads.

| Condition | Routing decision |
|---|---|
| All required workloads eligible | Restore approved regional traffic |
| Insufficient standby capacity | Pre-scale or selectively restore eligible workloads |
| Product dependency unavailable | Restrict affected product operations |
| Required screening unavailable | Hold affected payment processing |
| Unsafe data consistency | Block affected financial writes |
| Uncertain readiness | Do not assume failover eligibility |

Selective routing does not authorize partial financial
commitment, mandatory screening bypass or conflicting
customer balance authorities.

Eligibility is evaluated at the appropriate product,
operation and dependency boundary.

Customer inquiry and payment availability may therefore
recover at different times.

##### Controlled regional failback

![INFRA-10 — Authorized regional failback](assets/architecture/05-infrastructure/INFRA-10-controlled-failback.svg)

Automatic regional failback is disabled.

The recovered region must be resynchronized and independently
validated before an authorized operator initiates failback.

| Stage | Required control |
|---|---|
| Assess | Confirm recovered region health and capacity |
| Resynchronize | Restore required authoritative data consistency |
| Drain | Safely resolve or pause affected in-flight operations |
| Verify | Confirm final synchronization and readiness |
| Fence | Prevent conflicting former write authority |
| Promote | Establish the recovered region as eligible authority |
| Route | Restore approved customer traffic |
| Validate | Confirm technical and business recovery |
| Audit | Record action, evidence and outcome |

Every transition is conditional on the preceding safety
checks succeeding.

If failback cannot safely complete, the system retains or
restores an eligible operating configuration through a
controlled recovery decision.

It must not automatically re-enable a fenced write authority
without establishing consistency and exclusive ownership.

##### Command Centre integration

| Command Centre module | Infrastructure visibility |
|---|---|
| Executive Overview | Independent technical and business regional status |
| Service Topology | Active region, standby region and dependency health |
| Observability | Capacity, replication, routing and readiness signals |
| Recovery and Assurance | Failover, failback, scaling and recovery evidence |

Regional readiness, scaling, failover and failback remain
permanent operational capabilities after removal of the
temporary simulation and testing runtime.

##### Architecture validation register

| Reference | Outstanding validation |
|---|---|
| INFRA-V01 | Regional network isolation and routing |
| INFRA-V02 | Customer and external integration trust boundaries |
| INFRA-V03 | Restricted management access and action authorization |
| INFRA-V04 | Application readiness and load-balancer registration |
| INFRA-V05 | Safe horizontal scaling and consumer draining |
| INFRA-V06 | Downstream-aware scaling and admission control |
| INFRA-V07 | Continuous regional readiness and stale evidence |
| INFRA-V08 | Safe regional promotion and former-primary fencing |
| INFRA-V09 | Selective workload recovery under capacity constraints |
| INFRA-V10 | Controlled failback and resynchronization |
| INFRA-V11 | Technical and business recovery independence |
| INFRA-V12 | Shared-host capacity and common dependency limitations |

Regional recovery is validated under RS-07, with supporting
application, database, messaging and transaction recovery
validation across the applicable resilience scenarios.

No physical-site disaster recovery capability is claimed.



### 2.6 Resilience & Recovery Architecture

#### 2.6.1 Distributed resilience and centralized coordination

![RES-01 — Distributed resilience architecture](assets/architecture/06-resilience/RES-01-distributed-resilience.svg)

The architecture follows decentralized failure containment,
centralized operational visibility and coordinated recovery.

Resilience controls operate at the layer responsible for
the relevant failure boundary.

| Layer | Resilience responsibility |
|---|---|
| Global Traffic Router | Regional isolation and eligible traffic steering |
| Regional Load Balancer | Unhealthy gateway removal |
| Internal Load Balancer | Unhealthy application instance removal |
| API Gateway | Rate limiting and admission control |
| Banking services | Timeouts, circuit breakers and bounded retries |
| Asynchronous consumers | Backpressure, retry ownership and durable recovery |
| PostgreSQL | Atomicity, durability, replication and write safety |
| External integration adapters | Dependency isolation and outcome verification |
| Reconciliation | Financial discrepancy identification and recovery coordination |
| Operational Control | Authorized scaling, failover and recovery orchestration |
| Observability | Detection, correlation, alerting and recovery evidence |

Local resilience controls continue operating independently
of the Command Centre.

The Operational Control Service does not replace the
financial or processing ownership of banking services.

Recovery actions must preserve mandatory screening,
financial integrity and authorized access.

#### 2.6.2 Failure scenarios and recovery mechanisms

![RES-02 — Failure detection and recovery lifecycle](assets/architecture/06-resilience/RES-02-recovery-lifecycle.svg)

All eight approved resilience scenarios are mandatory.

Each scenario includes baseline establishment, controlled
failure injection, detection, containment, recovery,
technical validation, business validation and evidence.

The failure-injection mechanism belongs to the temporary
Simulation and Testing Plane.

The actual resilience and recovery mechanisms belong to
the permanent banking and operational architecture.

##### RS-01 — Downstream service unavailable

![RS-01 — Downstream failure and circuit-breaker recovery](assets/architecture/06-resilience/RS-01-downstream-unavailable.svg)

| Dimension | Architecture |
|---|---|
| Failure | Required downstream dependency becomes unavailable |
| Injection | Controlled dependency connectivity interruption |
| Detection | Dependency failures, timeouts and circuit-breaker signals |
| Containment | Open circuit and fail fast after configured threshold |
| Recovery | Limited half-open probes and controlled circuit restoration |
| Business impact | Affected payments delayed, held or rejected according to policy |
| Business recovery | Resume eligible operations and verify uncertain outcomes |
| Integrity | No screening bypass, blind resend or duplicate debit |

Circuit breakers operate at the owning service's
dependency boundary.

A failed mandatory screening dependency cannot be bypassed
through deferred external submission.

The diagram illustrates an external payment dependency
after the applicable financial commitment.

Recovery of other dependency types follows their own
mandatory validation and financial-state requirements.

##### RS-02 — Downstream latency and retry amplification

![RS-02 — Timeout and bounded retry behaviour](assets/architecture/06-resilience/RS-02-latency-timeout-retry.svg)

| Dimension | Architecture |
|---|---|
| Failure | Downstream response latency exceeds configured budget |
| Injection | Controlled network latency |
| Detection | Latency percentiles, timeout rate and retry activity |
| Containment | Dependency timeout, bounded retries and circuit breaking |
| Recovery | Backoff with jitter and eligible asynchronous recovery |
| Business impact | Increased response latency and pending transactions |
| Business recovery | Verify and resolve affected operations |
| Integrity | Stable operation identities and no nested retry amplification |

A timeout does not establish whether the downstream
operation committed.

Retry eligibility depends on the authoritative operation
state, remaining budget and applicable recovery policy.

The synchronous owner transfers retry responsibility only
after a durable asynchronous handoff.

If deferred recovery is prohibited, the owning service
must resolve the operation safely rather than silently
abandoning a committed debit.

##### RS-03 — Traffic surge and resource saturation

![RS-03 — Traffic surge containment and capacity recovery](assets/architecture/06-resilience/RS-03-traffic-surge.svg)

| Dimension | Architecture |
|---|---|
| Failure | Traffic exceeds sustainable processing capacity |
| Injection | Controlled k6 surge or burst |
| Detection | Attempted traffic, admission, saturation and latency |
| Containment | Rate limiting, concurrency limits and load shedding |
| Recovery | Downstream-aware scaling and controlled admission |
| Business impact | Increased throttling or delayed payment processing |
| Business recovery | Restore eligible throughput and resolve accepted work |
| Integrity | No loss of accepted payments or unsafe financial processing |

Attempted, admitted, accepted and completed traffic
are measured independently.

Rate limits protect admission. Concurrency limits
protect in-flight processing capacity.

Load shedding applies to eligible excess work.
Previously accepted durable financial obligations
must not be discarded to reduce resource pressure.

Scaling must account for database, messaging and
downstream dependency capacity.

##### RS-04 — Application instance failure

![RS-04 — Application crash and load-balancer recovery](assets/architecture/06-resilience/RS-04-application-crash.svg)

| Dimension | Architecture |
|---|---|
| Failure | Active application instance terminates |
| Injection | Controlled container termination |
| Detection | Health-check failure and instance availability |
| Containment | Remove unhealthy instance from routing |
| Recovery | Route to healthy capacity and replace failed instance |
| Business impact | Interrupted requests and uncertain operation outcomes |
| Business recovery | Resume or verify affected transactions |
| Integrity | Authoritative state and idempotent client retry |

Application instance replacement does not establish
whether interrupted financial operations committed.

The healthy instance verifies the original operation
using authoritative persistent records.

Where no healthy instance remains, affected operations
stay unavailable until eligible capacity is restored.

##### RS-05 — Database failure and replica promotion

![RS-05 — Database failure and controlled recovery](assets/architecture/06-resilience/RS-05-database-failure.svg)

| Dimension | Architecture |
|---|---|
| Failure | Critical primary database becomes unavailable |
| Injection | Controlled database termination or isolation |
| Detection | Connection failures and replication health |
| Containment | Suspend affected unsafe writes |
| Recovery | Assess replica, fence former primary and promote |
| Business impact | Interrupted or delayed financial processing |
| Business recovery | Verify interrupted operations and reconcile |
| Integrity | Zero loss of protected acknowledged records |

Database promotion requires eligible replication
evidence and independently established fencing.

A successful promotion does not automatically authorize
protected writes if the required post-promotion durability
condition cannot be maintained.

Technical and business recovery remain independently
measured.

##### RS-06 — Messaging backlog and consumer failure

![RS-06 — Messaging backlog and controlled clearance](assets/architecture/06-resilience/RS-06-messaging-backlog.svg)

| Dimension | Architecture |
|---|---|
| Failure | Consumer interruption or insufficient processing capacity |
| Injection | Controlled consumer suspension or slowdown |
| Detection | Queue depth, oldest-message age and processing lag |
| Containment | Bounded intake, admission control and backpressure |
| Recovery | Restore consumers and scale within downstream capacity |
| Business impact | Increased outstanding payment count and age |
| Business recovery | Clear eligible backlog and validate payment outcomes |
| Integrity | No lost accepted messages or duplicate financial operations |

GMT and Wire backlog exposure is tracked independently.

Scheduled Wire settlement-window waiting is distinguished
from a technical consumer backlog.

The Command Centre identifies the applicable waiting
reason, outstanding count, transaction value, age and
estimated clearance risk.

Recovery must not create a second traffic surge by
draining queues beyond downstream capacity.

##### RS-07 — Simulated regional outage

![RS-07 — Regional isolation and controlled failover](assets/architecture/06-resilience/RS-07-regional-outage.svg)

| Dimension | Architecture |
|---|---|
| Failure | Active simulated region becomes unavailable |
| Injection | Controlled isolation of regional resources |
| Detection | Regional health and dependency readiness |
| Containment | Isolate affected traffic and unsafe writes |
| Recovery | Validate standby, fence, promote and redirect |
| Business impact | Product-specific availability and processing interruption |
| Business recovery | Restore eligible operations and reconcile affected payments |
| Integrity | Exclusive write authority and protected acknowledged data |

Regional recovery follows the readiness and failover
architecture defined in Section 2.5.

Selective recovery is permitted only where the relevant
product and operation remain safe.

Automatic failback is disabled.

This scenario demonstrates logical regional resilience
on a shared physical host, not physical disaster recovery.

##### RS-08 — Partial transaction and uncertain outcome

![RS-08 — Partial transaction recovery and reconciliation](assets/architecture/06-resilience/RS-08-partial-transaction.svg)

| Dimension | Architecture |
|---|---|
| Failure | Processing interrupted after a durable financial or external operation |
| Injection | Interrupt response after external instruction acceptance |
| Detection | Incomplete lifecycle, missing outcome or reconciliation discrepancy |
| Containment | Preserve committed financial state and prevent blind retry |
| Recovery | Verify authoritative records and resume missing operation |
| Business impact | Payment remains pending or under verification |
| Business recovery | Complete accounting or execute verified compensation |
| Integrity | No duplicate debit, external submission or unexplained discrepancy |

The illustrated scenario interrupts the external response
after the network accepts the instruction.

Other applicable partial-transaction boundaries include
Ledger commit response loss, interrupted outbox publication
and incomplete internal settlement accounting.

These boundaries are validated using stable operation
identities, authoritative verification and reconciliation.

An unknown external outcome is not classified as a
confirmed unsuccessful payment.

##### Scenario recovery targets

| Scenario | Technical RTO | Business RTO |
|---|---:|---:|
| RS-01 Downstream unavailable | 30 seconds | 2 minutes* |
| RS-02 Downstream latency | 30 seconds | 2 minutes* |
| RS-03 Traffic surge | 15 seconds | 60 seconds |
| RS-04 Application crash | 10 seconds | 30 seconds |
| RS-05 Database failure | 30 seconds | 2 minutes |
| RS-06 Messaging backlog | 30 seconds | 5 minutes |
| RS-07 Regional outage | 60 seconds | 5 minutes |
| RS-08 Partial transaction | 30 seconds | 5 minutes* |

*Where recovery depends on restoration of an unavailable
external dependency, the applicable post-restoration
recovery interval is measured separately from total
disruption duration.

Failure detection and containment remain measured
from the applicable failure onset.

The targets are inherited from PLN-002 and require
validation through the Integrated Test Strategy.

They are not measured or achieved results.

#### 2.6.3 Automated and manual recovery

Routine policy denial may be automatic; disruptive cyber containment and cyber recovery require human authorization. Security Assurance recommends, Security Approver authorizes, Operational Control executes allowlisted actions and independent evidence verifies the outcome.


![RES-03 — Recovery authorization and safety controls](assets/architecture/06-resilience/RES-03-recovery-authorization.svg)

Recovery uses deterministic policies and authorized
operational actions.

No AI model independently authorizes or executes
financial recovery or infrastructure failover.

| Recovery action | Automatic | Authorized manual |
|---|---|---|
| Application restart or replacement | Yes | Yes |
| Eligible application scaling | Yes | Yes |
| Eligible consumer scaling | Yes | Yes |
| Controlled technical retry | Yes | Yes |
| Database failover | Policy-dependent | Yes |
| Regional failover | Policy-dependent | Yes |
| Regional failback | No | Yes |
| Reconciliation | Yes | Yes |
| Verified financial compensation | Policy-dependent | Yes |
| Dead-letter replay | No | Yes |
| Incident closure | No | Yes |
| Direct customer balance adjustment | No | No |
| Mandatory screening bypass | No | No |

Manual authorization does not override financial
integrity, security or readiness checks.

Verified compensation is executed through the owning
service's controlled financial operation.

Operators cannot directly modify authoritative balances.

Automatic and manual actions share the applicable
eligibility, idempotency, concurrency and audit controls.

Every operational recovery action records its trigger,
actor or policy identity, target, authorization,
preconditions, execution result and supporting evidence.

The durable action history is independent of routine
telemetry retention.

##### CY-07 — Containment authorization

![CY-07 — Containment authorization](assets/architecture/cybersecurity/CY-07.svg)

Routine denial, rate limiting and untrusted artifact rejection automatic. Disruptive containment human-authorized. Scope, target, action, expiry, identity and incident validated; allowlisted idempotent operations, no arbitrary shell or unrestricted Docker socket.

##### CY-10 — Trusted cyber recovery

![CY-10 — Trusted cyber recovery](assets/architecture/cybersecurity/CY-10.svg)

Track C0 onset, C1 detection, C2 verified containment, C3 verified remediation, C4 authorization, C5 restoration, C6 final clearance. Record C2-C1 and C2-C0 separately; unknown onset remains unknown. Preserve independent technical and business timestamps. No universal cyber RTO; existing operational targets unchanged.

##### CY-11 — Security-aware failover

![CY-11 — Security-aware failover](assets/architecture/cybersecurity/CY-11.svg)

Check trusted artifact, configuration, identities, network, data, containment, fresh monitoring and applicable approval. Failed or Unknown mandatory condition blocks affected action. Ordinary operational failover may be automatic; cyber failover human-authorized. Shared compromise can block both regions.

#### 2.6.4 Independent technical and business recovery

![RES-04 — Independent recovery and closure criteria](assets/architecture/06-resilience/RES-04-independent-recovery.svg)

Technical recovery and business recovery are separate
assurance dimensions.

A healthy application, successful database promotion
or green infrastructure dashboard does not establish
that all affected payments have recovered.

##### Technical recovery criteria

| Dimension | Required evidence |
|---|---|
| Service availability | Required instances healthy and eligible |
| Dependencies | Required downstream interfaces available |
| Latency | Applicable response-time criteria restored |
| Errors | Technical failure rate within applicable limits |
| Capacity | Sustainable processing and resource utilization |
| Data readiness | Required replication and write safety established |
| Routing | Eligible traffic reaching healthy destinations |

##### Business recovery criteria

| Dimension | Required evidence |
|---|---|
| Payment availability | Eligible product operations restored |
| Accepted transactions | All affected accepted payments accounted for |
| Outstanding processing | Required recovery and reconciliation completed |
| Financial integrity | No duplicate debit or unexplained discrepancy |
| Settlement | Authoritative outcomes and accounting consistent |
| Manual intervention | Required operational cases resolved |
| Customer status | Lifecycle accurately reflects authoritative outcome |

Legitimate scheduled settlement waiting does not
automatically constitute an unresolved incident.

A payment may remain legitimately pending after
incident recovery if its state, scheduled obligation
and financial integrity are fully established.

An incident-caused unresolved transaction remains
outstanding until the required assurance criteria
are satisfied.

##### Illustrative recovery snapshot

The following example represents a synthetic RS-05
database recovery event.

It is not an observed experiment result.

| Recovery measure | Illustrative value |
|---|---:|
| Technical recovery target | 30 seconds |
| Technical recovery achieved | 24 seconds |
| Business recovery target | 2 minutes |
| Business recovery elapsed | 1 minute 42 seconds |
| Impacted transactions | 250 |
| Resolved transactions | 242 |
| Outstanding transactions | 8 |
| Pending reconciliation | 5 |
| Pending manual intervention | 3 |
| Technical status | Recovered |
| Business status | Recovery in progress |

The technical recovery target has been met in this
illustrative example.

Business recovery remains in progress because eight
affected transactions require further resolution.

The business RTO cannot yet be recorded as achieved.

##### Incident closure criteria

| Closure requirement | Required outcome |
|---|---|
| Technical recovery | Validated |
| Business recovery | Validated |
| Affected transactions | Fully accounted for |
| Financial integrity | Established |
| Required operational cases | Resolved |
| Recovery measurements | Recorded |
| RTO and RPO assessment | Recorded |
| Incident evidence | Preserved |
| Closure authorization | Recorded |

An RTO breach remains a recorded performance and
resilience failure even if the incident is subsequently
resolved.

A missed RTO does not permanently prevent incident
closure once the required recovery and integrity
conditions have been satisfied.

Automatic validation may establish closure eligibility.
Final incident closure remains an authorized
operational action.

##### Command Centre integration

| Module | Recovery responsibility |
|---|---|
| Executive Overview | Business exposure and independent recovery status |
| Service Topology | Failure origin, propagation and affected dependencies |
| Observability | Technical signals, alerts, logs and traces |
| Traffic Management | Controlled workload and admission evidence |
| Resilience Experiments | Scenario execution and failure-injection evidence |
| Recovery and Assurance | Recovery actions, outstanding cases and closure |

The permanent resilience architecture remains
operational after the temporary testing runtime
is removed.

##### Architecture validation register

| Reference | Outstanding validation |
|---|---|
| RES-V01 | Circuit-breaker isolation and recovery |
| RES-V02 | Timeout budgets and retry amplification |
| RES-V03 | Surge containment and sustainable recovery |
| RES-V04 | Application crash and idempotent continuation |
| RES-V05 | Database failover and protected data durability |
| RES-V06 | Backlog containment and durable clearance |
| RES-V07 | Regional isolation and safe failover |
| RES-V08 | Partial-transaction recovery and reconciliation |
| RES-V09 | Automatic and manual recovery authorization |
| RES-V10 | Independent technical and business recovery |
| RES-V11 | Scenario-specific RTO and RPO evidence |
| RES-V12 | Incident closure and durable operational audit |

All eight operational resilience scenarios remain mandatory
release acceptance obligations.



##### CY-13 — Independent recovery assurance

![CY-13 — Independent recovery assurance](assets/architecture/cybersecurity/CY-13.svg)

Four independently assessed outcomes; restored business does not close security incident. Pre-recovery authorization differs from final clearance. Zero lost acknowledged transactions and unauthorized postings remain mandatory.

### 2.7 Observability Architecture

#### 2.7.1 Observability platform and telemetry collection

![OBS-01 — Observability platform architecture](assets/architecture/07-observability/OBS-01-observability-platform.svg)

Observability is a permanent architectural capability
supporting proactive detection, operational diagnosis,
business impact assessment and recovery assurance.

The platform collects actual telemetry from the
application, domain, infrastructure and external
network simulation boundaries.

| Component | Responsibility |
|---|---|
| OpenTelemetry SDK | Application instrumentation and context propagation |
| OpenTelemetry Collector | Telemetry reception, processing and export |
| Prometheus | Metrics collection, storage and rule evaluation |
| Loki | Structured log aggregation and retrieval |
| Tempo | Distributed trace storage and retrieval |
| Grafana | Detailed engineering visualization and investigation |
| Alertmanager | Metrics-based alert routing and grouping |
| Infrastructure exporters | Runtime, database and infrastructure metrics |
| SLO Engine | Persistent availability and error-budget measurement |
| Command Centre Backend | Operational and business telemetry aggregation |
| Telemetry watchdog | Independent visibility and freshness assessment |

Grafana provides detailed engineering investigation.

The Resilience Command Centre provides integrated
business, technical and operational visibility.

The Command Centre does not replace the underlying
telemetry stores or Grafana.

##### Telemetry collection pipeline

![OBS-02 — Asynchronous telemetry collection](assets/architecture/07-observability/OBS-02-telemetry-pipeline.svg)

Application instrumentation exports telemetry
asynchronously through bounded buffers.

Prometheus scrapes the configured Collector metrics
endpoint and applicable infrastructure exporters.

Structured logs and distributed traces are exported
to Loki and Tempo respectively through compatible
Collector pipelines.

Grafana queries the underlying telemetry stores.

The Command Centre Backend aggregates authorized
telemetry queries and authoritative business signals.

The precise Collector exporters, scrape configuration
and supported ingestion protocols are established
during implementation.

##### Technical signal coverage

| Layer | Representative signals |
|---|---|
| Customer UI | Request duration, errors and customer journey outcomes |
| Global Router | Regional routing, destination health and traffic distribution |
| Load Balancers | Healthy instances, connection counts and routing failures |
| API Gateway | Throughput, latency, authentication and throttling |
| Product services | Processing latency, lifecycle outcomes and concurrency |
| Shared services | Dependency latency, errors and screening outcomes |
| PostgreSQL | Connections, locks, transaction duration, WAL and replication lag |
| Redis | Latency, memory, errors and rate-limit activity |
| Messaging | Queue depth, oldest-message age, lag and processing rate |
| External networks | Availability, latency, acknowledgements and settlement |
| Runtime infrastructure | CPU, memory, container restarts and resource saturation |
| Operational Control | Scaling, failover, recovery and action outcomes |
| Observability platform | Export failures, dropped telemetry and ingestion health |

##### Business signal coverage

| Business measure | Authoritative source |
|---|---|
| Product availability | Product outcomes and applicable service criteria |
| Accepted payments | GMT and Wire transaction records |
| Completed payments | Confirmed lifecycle and accounting evidence |
| Rejected payments | Business validation and screening outcomes |
| Technical failures | Processing outcomes and failure classifications |
| Outstanding transactions | Product lifecycle and reconciliation records |
| Outstanding transaction value | Authoritative product transaction amounts |
| Financial discrepancies | Ledger and reconciliation evidence |
| Settlement exposure | Product and external network records |
| Business recovery | Recovery and reconciliation assurance |

Transaction counts and values must not be inferred
solely from infrastructure health metrics.

Financial exposure is not automatically equivalent
to realized financial loss.

#### 2.7.2 Distributed tracing and correlation

##### Synchronous request tracing

![OBS-03 — Synchronous trace propagation](assets/architecture/07-observability/OBS-03-synchronous-tracing.svg)

Trace context is propagated across applicable
customer, gateway and service boundaries.

Each participating service creates spans for its
own operations and relevant dependency calls.

The illustrated sequence represents a selected
validation segment rather than the complete
payment lifecycle.

Telemetry export remains outside the synchronous
banking response dependency chain.

##### Asynchronous transaction correlation

![OBS-04 — Long-running payment trace correlation](assets/architecture/07-observability/OBS-04-asynchronous-trace-correlation.svg)

A persistent Transaction ID correlates the entire
payment lifecycle across multiple traces.

Long-running Wire settlement and deferred GMT
recovery do not require a single trace to remain
open throughout the business processing interval.

Asynchronous processing creates appropriate
trace segments linked to earlier processing
context.

| Identifier | Correlation responsibility |
|---|---|
| Transaction ID | End-to-end business payment lifecycle |
| Trace ID | Individual distributed execution trace |
| Span ID | Specific operation within a trace |
| Idempotency key | Original customer submission identity |
| Financial operation ID | Authoritative financial operation |
| Event ID | Durable message and consumer processing |
| External instruction reference | External payment outcome verification |
| Incident ID | Operational failure and recovery correlation |
| Experiment ID | Controlled resilience experiment correlation |
| Change ID | Deployment or configuration change correlation |

Applicable context is propagated through HTTP
requests, durable messages and recovery commands.

Sensitive identifiers and financial data must
not be exposed in unrestricted telemetry.

Idempotency keys and other sensitive references
require appropriate masking or protected correlation.

Transaction IDs, trace IDs and customer identifiers
must not be used as unbounded Prometheus metric labels.

High-cardinality transaction investigation belongs
in authorized logs, traces and business records.

#### 2.7.3 Proactive failure detection and alerting

##### Failure detection architecture

![OBS-05 — Event-driven and metrics-based detection](assets/architecture/07-observability/OBS-05-failure-detection.svg)

The platform combines direct failure events with
metrics-based detection.

Directly detectable critical events use an
event-driven alert path rather than relying
exclusively on periodic metric evaluation.

Prometheus rules and Alertmanager identify and
route applicable metrics-based conditions.

The alert pipeline correlates related signals,
deduplicates repeated notifications and
determines affected technical and business scope.

| Detection method | Representative condition |
|---|---|
| Direct application event | Circuit opens or critical operation fails |
| Runtime event | Application instance terminates |
| Health monitoring | Required dependency becomes unavailable |
| Metrics threshold | Resource or latency saturation |
| Rate-based rule | Sustained error or timeout increase |
| Business outcome rule | Abnormal incomplete payment accumulation |
| Reconciliation signal | Financial or processing discrepancy |
| SLO rule | Error-budget or burn-rate threshold |
| Freshness watchdog | Telemetry or readiness evidence becomes stale |

Proactive detection means identifying emerging
degradation or failure promptly through observable
signals and configured policies.

It does not imply guaranteed prediction of every
failure before customer impact.

##### Alert delivery and operational response

![OBS-06 — Alert delivery and recovery coordination](assets/architecture/07-observability/OBS-06-alert-delivery-sequence.svg)

The Command Centre Backend pushes active alert
updates using Server-Sent Events.

Operational users do not need to manually refresh
a dashboard to discover directly detectable
critical conditions.

Eligible automated recovery actions are submitted
to Operational Control.

The alerting system cannot independently override
recovery authorization, readiness or integrity
requirements.

##### Alert severity model

| Priority | Classification | Expected handling |
|---|---|---|
| P0 | Critical integrity or severe business-impact condition | Immediate |
| P1 | Major service or business degradation | Prompt intervention |
| P2 | Warning or emerging operational risk | Assess and monitor |
| P3 | Informational or low-impact operational event | Record and review |

Severity is determined by applicable impact,
scope, duration, financial exposure and integrity
risk.

Repeated low-severity events may escalate when
their combined behaviour indicates a more serious
condition.

##### Alert lifecycle

![OBS-07 — Alert lifecycle and incident closure](assets/architecture/07-observability/OBS-07-alert-lifecycle.svg)

| Control | Required behaviour |
|---|---|
| Correlation | Associate related signals with the applicable incident |
| Deduplication | Avoid repeated independent alerts for the same condition |
| Grouping | Present related symptoms and affected dependencies together |
| Suppression | Reduce redundant symptoms without hiding critical conditions |
| Acknowledgement | Record operator awareness and ownership |
| Escalation | Increase priority when applicable exposure or duration increases |
| Resolution | Validate the applicable recovery condition |
| Closure | Record authorized incident closure and evidence |

Acknowledgement does not establish recovery.

Technical recovery does not automatically resolve
outstanding business recovery alerts.

Critical business-impact alerts remain active
until their applicable recovery conditions
have been satisfied.

An alert may be resolved independently of final
incident closure when its specific condition
has recovered.

##### Observability performance targets

| Measure | Approved target |
|---|---:|
| Directly detectable critical failure detection | Within 5 seconds |
| Alert visibility after detection | Within 1 second |
| Combined detection and visibility | Within 6 seconds |
| Command Centre metric refresh | Within 5 seconds |
| Stale visibility identification | Within 10 seconds |
| Log ingestion latency | P95 within 3 seconds |
| Trace span ingestion latency | P95 within 5 seconds |
| Payment trace coverage | 100% |
| Instrumentation latency overhead | P95 within 5 ms |

The combined six-second target applies to
directly detectable critical failures.

Metrics-derived conditions may require the
configured evaluation interval or observation
window.

Exact scrape intervals, alert evaluation
intervals, event-delivery latency and rule
thresholds require implementation validation.

The 100% payment trace coverage requirement
remains unchanged.

Full tracing at the approved stress workload
remains a resource and performance feasibility risk.

##### CY-05 — Security detection and correlation

![CY-05 — Security detection and correlation](assets/architecture/cybersecurity/CY-05.svg)

Sources include CIAM, gateway, services, DB, messaging, infrastructure, CI/CD, AML/Fraud and Operational Control. Versioned direct and correlated rules; incident grouping and deduplication. P0 confirmed compromise or critical control failure; P1 suspected compromise; P2 repeated unauthorized activity; P3 isolated unsuccessful attempt. Direct critical detection <=5s, visibility <=1s; correlated clock starts at sufficient evidence.

##### CY-06 — Independent audit and alerts

![CY-06 — Independent audit and alerts](assets/architecture/cybersecurity/CY-06.svg)

Ordinary telemetry is bounded asynchronous; loss detectable. Mandatory audit has zero acknowledged loss and independent protection. Privileged actions require durable audit; emergency handling must preserve accountability. Command Centre outage must not suppress critical alerts. Stale evidence is Unknown. Events include ID, UTC, source, caller, target, action, outcome, region, correlation, severity and policy; exclude secrets.

#### 2.7.4 Availability, SLO and error-budget architecture

##### Persistent SLO Engine

![OBS-08 — Availability and error-budget measurement](assets/architecture/07-observability/OBS-08-slo-engine.svg)

A lightweight persistent SLO Engine operates
within the Observability Plane.

It combines technical service signals,
authoritative product outcomes, reconciliation
evidence and change or experiment records.

Availability is measured independently for
the applicable business and technical services.

| Service | Availability objective |
|---|---:|
| Balance and status inquiry | 99.99% |
| GMT payment service | 99.95% |
| Wire payment service | 99.95% |
| Resilience Command Centre | 99.90% |

##### Illustrative availability budgets

| Availability objective | 30-day budget | 365-day budget |
|---|---:|---:|
| 99.99% | 4.32 minutes | 52.56 minutes |
| 99.95% | 21.60 minutes | 4.38 hours |
| 99.90% | 43.20 minutes | 8.76 hours |

These figures are mathematical examples based
on the stated measurement periods.

The SLO Engine uses actual calendar-period
duration for operational calculations.

A short simulation cannot establish achievement
of a full monthly or annual production SLO.

##### Availability interval classification

![OBS-09 — Availability classification and budget treatment](assets/architecture/07-observability/OBS-09-availability-classification.svg)

| Classification | Measurement treatment |
|---|---|
| Available | Applicable service criteria satisfied |
| Degraded | Evaluate against defined availability criteria |
| Unavailable | Applicable service criteria not satisfied |
| Unknown | Insufficient evidence, never automatically counted as available |
| Planned maintenance | Exclude only where approved policy permits |
| Unplanned outage | Consume applicable operational error budget |
| Change failure | Consume applicable operational error budget |
| Maintenance overrun | Consume applicable operational error budget |
| Isolated controlled experiment | Record separately from operational measurement |

Experiment classification does not permit
hiding an unplanned operational failure.

Any unintended operational impact from an
experiment remains subject to applicable
operational availability accounting.

Gross availability preserves the complete
observed service history.

Policy-adjusted availability applies only
authorized exclusions.

Overlapping outage intervals must not be
double-counted for the same service and
measurement scope.

Unknown intervals remain visible and are
handled according to the approved measurement
policy.

##### Error-budget calculations

For a time-based availability objective:

    Allocated budget = measurement duration x (1 - SLO)

    Remaining budget = allocated budget - consumed budget

    Consumption percentage = consumed budget / allocated budget x 100

    Burn rate = observed unavailability rate / permitted unavailability rate

Burn rate is evaluated over configured
observation windows.

Projected exhaustion is estimated from
remaining budget and the applicable recent
consumption rate.

Forecasts must identify their measurement
window and remain distinguishable from
observed consumption.

##### Error-budget status thresholds

| Budget consumed | Status |
|---|---|
| 0% to below 50% | Normal |
| 50% to below 80% | Warning |
| 80% to below 100% | Critical |
| 100% or greater | Breached |

Burn-rate alerts operate independently of
cumulative budget-consumption thresholds.

Rapid consumption may require intervention
before a cumulative warning threshold is
reached.

Budget breach triggers applicable operational
review and release-restriction assessment.

It does not automatically authorize unsafe
financial or infrastructure changes.

##### Change registry integration

| Change record | Required information |
|---|---|
| Identity | Change ID and description |
| Planned window | Approved start and end |
| Actual execution | Actual start and end |
| Scope | Affected services and operations |
| Outcome | Successful, failed, rolled back or incomplete |
| Impact | Observed technical and business degradation |
| Budget treatment | Applicable consumed or excluded intervals |
| Evidence | Deployment, configuration and recovery references |

The change registry supports correlation
between deployment activity, configuration
changes and availability impact.

The experiment registry distinguishes
authorized resilience experiments from
ordinary operational incidents.

Persistent SLO and change-history storage
requires explicit capacity and durability
allocation.

#### 2.7.5 Observability platform resilience

![OBS-10 — Telemetry failure isolation](assets/architecture/07-observability/OBS-10-telemetry-failure-isolation.svg)

Banking services must remain independent of
telemetry platform availability.

Financial persistence, mandatory screening
evidence and operational audit records are
not disposable telemetry.

| Failure condition | Required response |
|---|---|
| Collector unavailable | Bounded buffering and asynchronous retry |
| Telemetry store unavailable | Isolate export failure from banking |
| Export buffer exhausted | Drop eligible telemetry and record loss |
| Metrics unavailable | Mark affected metrics stale or unknown |
| Logs unavailable | Expose investigation visibility degradation |
| Traces unavailable | Expose trace coverage degradation |
| Command Centre unavailable | Preserve normal banking processing |
| Required readiness evidence unavailable | Restrict affected unsafe recovery actions |

Telemetry loss must be observable through
applicable counters, watchdog signals and
recovery evidence.

The watchdog must not depend exclusively on
the failed telemetry path it monitors.

The exact independent watchdog and degraded
alert-delivery mechanism remain implementation
validation items.

Local failure containment remains operational
when centralized observability is unavailable.

The system must not assume successful
recovery solely because telemetry has stopped
reporting failures.

##### Resource isolation and telemetry safeguards

| Control | Design |
|---|---|
| Export processing | Asynchronous and bounded |
| Buffer capacity | Explicit memory and queue limits |
| Retry behaviour | Bounded backoff and retry budgets |
| Cardinality | Controlled metric labels |
| Sensitive data | Redaction and restricted access |
| Time correlation | Consistent timestamps and clock validation |
| Storage growth | Retention and resource limits |
| Platform monitoring | Collector, exporter and store health |
| Banking isolation | No synchronous dependency on telemetry export |

Raw metrics, logs and traces are retained
for seven days.

Aggregated metrics are retained for at
least one year.

Required incident, experiment, recovery,
security and financial evidence is preserved
according to its separate lifecycle policy.

The telemetry recovery-point requirement
is no more than 30 seconds of loss within
the defined recovery scope.

Permitting bounded telemetry drops during
an extended outage does not waive that
requirement.

Any observed loss beyond the approved
recovery-point or trace-coverage target
is recorded as a validation failure.

##### Architecture validation register

| Reference | Outstanding validation |
|---|---|
| OBS-V01 | End-to-end telemetry collection from all applicable layers |
| OBS-V02 | Asynchronous export and banking latency isolation |
| OBS-V03 | Synchronous trace propagation |
| OBS-V04 | Long-running asynchronous transaction correlation |
| OBS-V05 | Direct-event and metrics-based failure detection |
| OBS-V06 | Alert correlation, deduplication and severity |
| OBS-V07 | Critical detection and alert-delivery latency |
| OBS-V08 | Persistent availability and error-budget accuracy |
| OBS-V09 | Change and experiment interval classification |
| OBS-V10 | Stale and unknown visibility handling |
| OBS-V11 | Collector and telemetry-store failure isolation |
| OBS-V12 | Full payment trace coverage under target workload |
| OBS-V13 | Telemetry retention and evidence preservation |
| OBS-V14 | Resource consumption and instrumentation overhead |
| OBS-V15 | Independent watchdog and degraded alert delivery |

Observability validation applies across
all eight mandatory resilience scenarios.

No telemetry, availability or recovery
target is represented as achieved before
execution evidence is available.



### 2.8 Enterprise Resilience Command Centre & Simulation Architecture

#### 2.8.1 Command Centre architecture and user experience

![CC-01 — Command Centre component architecture](assets/architecture/08-command-centre/CC-01-command-centre-architecture.svg)

The Enterprise Resilience Command Centre provides integrated
technical, business and operational visibility across the
banking platform.

| Component | Responsibility |
|---|---|
| React and TypeScript frontend | Modular operational user experience |
| FastAPI backend | Authorized aggregation and command routing |
| REST interfaces | Queries, configuration and operational requests |
| Server-Sent Events | Live alerts and operational status updates |
| Telemetry adapters | Metrics, logs, traces and SLO information |
| Business adapters | Authoritative payment and recovery information |
| Operational adapters | Authorized operational and testing commands |
| Grafana | Detailed engineering investigation |

The frontend does not directly access authoritative databases.

The Command Centre Backend enforces authorization independently
of frontend control visibility.

Loss of the Command Centre does not inherently interrupt
normal banking processing.

##### Unified landing screen

![CC-02 — Six-module Command Centre landing wireframe](assets/architecture/08-command-centre/CC-02-landing-wireframe.svg)

The desktop landing screen presents six operational modules
in a three-column by two-row arrangement.

Each module expands into a dedicated workspace.

The responsive implementation reflows modules for smaller
screens without losing essential operational information.

| Shared interface control | Responsibility |
|---|---|
| Product filter | GMT, Wire or combined scope |
| Time filter | Consistent investigation interval |
| Experiment filter | Correlate controlled failure evidence |
| Active experiment indicator | Persistent experiment visibility |
| Critical alert indicator | Persistent high-priority alert visibility |
| Workspace navigation | Direct access to relevant investigation |

Alerts remain visible when navigating between modules.

Severity and operational status are communicated through
text and colour rather than colour alone.

The wireframes are illustrative design specifications.
All displayed values are synthetic.

##### Module 01 — Executive Overview

![CC-03 — Executive Overview wireframe](assets/architecture/08-command-centre/CC-03-executive-overview.svg)

| Capability | Presentation |
|---|---|
| Product availability | Independent GMT and Wire status |
| Payment outcomes | Accepted, completed, rejected and technically failed |
| Business exposure | Outstanding count, value and ageing |
| Recovery | Independent technical and business status |
| Availability | SLO, error budget and burn-rate indicators |
| Operational risk | Active incidents and unresolved discrepancies |

The module distinguishes business rejection from technical
processing failure.

Outstanding transaction value represents financial exposure,
not automatically realized financial loss.

##### Module 02 — Service Topology

![CC-04 — Service Topology wireframe](assets/architecture/08-command-centre/CC-04-service-topology.svg)

The topology presents predefined architectural relationships
with dynamically updated runtime health.

| Capability | Presentation |
|---|---|
| Logical topology | Banking services and dependencies |
| Runtime topology | Regions, instances and infrastructure |
| Failure origin | Identified initiating failure boundary |
| Failure propagation | Affected downstream and upstream components |
| Unaffected services | Independently healthy components |
| Recovery state | Current health and remaining impact |
| Investigation | Selected component details and correlated telemetry |

The wireframe illustrates a selected dependency path rather
than the complete enterprise topology.

The implemented topology must include all applicable banking
services, infrastructure and external dependencies.

##### Module 03 — Observability

![CC-05 — Observability workspace wireframe](assets/architecture/08-command-centre/CC-05-observability.svg)

| Capability | Presentation |
|---|---|
| Metrics | Throughput, latency, errors and resource utilization |
| Database | Connection pressure, locks and replication |
| Messaging | Queue depth, age and processing lag |
| Resilience | Retries, timeouts, breakers and throttling |
| Logs | Structured and authorized investigation |
| Traces | Synchronous and asynchronous transaction correlation |
| Comparison | Baseline, disruption and recovery intervals |
| Grafana | Detailed engineering investigation |

Missing or stale information is explicitly identified.

The interface must not display stale healthy values as
current operational evidence.

##### Module 04 — Traffic Management

![CC-06 — Traffic Management workspace wireframe](assets/architecture/08-command-centre/CC-06-traffic-management.svg)

| Capability | Presentation |
|---|---|
| Workload configuration | TPS, product mix, profile and duration |
| Execution | Authorized start and stop |
| Traffic visibility | Attempted, admitted and throttled rates |
| Payment visibility | Bank ACK and completion rates |
| Capacity | Admission limits and downstream saturation |
| Safety | Automatic stop conditions |
| History | Workload and experiment correlation |

Traffic Management generates actual banking API requests
through the customer-facing banking architecture.

The illustrative rates in the wireframe are independently
measured signals, not a complete transaction-conservation
calculation.

##### Module 05 — Resilience Experiments

![CC-07 — Resilience Experiments workspace wireframe](assets/architecture/08-command-centre/CC-07-resilience-experiments.svg)

All eight approved resilience scenarios appear in the
experiment catalog.

| Capability | Presentation |
|---|---|
| Scenario selection | RS-01 through RS-08 |
| Configuration | Allowlisted target and permitted parameters |
| Preconditions | Authorization, baseline and readiness |
| Execution | Active fault, elapsed time and current status |
| Safety | Automatic termination and emergency stop |
| Evidence | Baseline, disruption and recovery |
| History | Previous experiments and repeatability |

Only one resilience experiment may be active at a time.

Controlled workload generation may continue during the
experiment where the applicable safety policy permits.

##### Module 06 — Recovery and Assurance

![CC-08 — Recovery and Assurance workspace wireframe](assets/architecture/08-command-centre/CC-08-recovery-assurance.svg)

| Capability | Presentation |
|---|---|
| Technical recovery | Independent status and RTO measurement |
| Business recovery | Independent status and RTO measurement |
| RPO | Protected-data recovery evidence |
| Financial assurance | Duplicate, lost and inconsistent transactions |
| Outstanding work | Count, value, reason and ageing |
| Recovery actions | Authorized operational commands |
| Investigation | Reconciliation cases and supporting evidence |
| Closure | Eligibility checks and authorized closure |
| Audit | Action identity, justification and outcome |

Operators cannot directly adjust balances or force
transactions into an unsupported lifecycle state.

Recovery actions are routed through authorized operational
and owning-service interfaces.

##### CY-14 — Security posture

![CY-14 — Security posture](assets/architecture/cybersecurity/CY-14.svg)

Persistent indicator across existing six modules; no seventh module. Normal means no known active threat with current evidence, not guaranteed absence. Contained requires final clearance before Normal. Aggregate incidents conservatively; unknown evidence must not be represented as healthy.

##### CY-15 — Security incident detail

![CY-15 — Security incident detail](assets/architecture/cybersecurity/CY-15.svg)

Reuse Command Centre backend and persistence; Security Assurance logical module owns incident lifecycle. OCS authoritative for execution; audit independently protected. REST and SSE with RBAC; refresh <=5s, alert visibility <=1s, stale <=10s. Security Analyst investigates, Approver authorizes, Operator executes, Observer sees general posture; Admin configuration only as authorized.

##### CY-16 — Business cybersecurity impact

![CY-16 — Business cybersecurity impact](assets/architecture/cybersecurity/CY-16.svg)

Business view exposes availability, impacted customers, held payments, exposure and confirmed loss, not sensitive investigation details. Blocked requests are not financial savings. All deployed metrics derive from actual backend evidence.

#### 2.8.2 Workload generation architecture

![CC-09 — Actual banking workload generation](assets/architecture/08-command-centre/CC-09-workload-generation.svg)

The temporary Workload Controller manages k6 execution.

k6 uses synthetic customer identities and actual banking
authentication and API interfaces.

It does not write directly to banking databases or generate
fabricated successful payment outcomes.

| Workload dimension | Supported configuration |
|---|---|
| Target throughput | Configurable transactions per second |
| Product mix | GMT, Wire and eligible inquiry operations |
| Profile | Steady, ramp, surge and burst |
| Duration | Configurable within safety limits |
| Customer population | Synthetic preconfigured accounts |
| Execution | Authorized start and stop |
| Correlation | Workload ID and applicable experiment ID |

##### Traffic measurement boundaries

| Measure | Source |
|---|---|
| Target TPS | Workload configuration |
| Attempted TPS | k6 execution |
| Admitted TPS | Gateway admission |
| Throttled TPS | Gateway rejection and admission signals |
| Bank ACK rate | Durable payment acceptance |
| Completed payment rate | Confirmed product completion |
| Outstanding work | Authoritative product lifecycle |

These measures are not interchangeable.

Bank ACK and payment completion may occur at different
times, particularly for asynchronous Wire processing.

| Workload level | Approved target |
|---|---:|
| Sustained | 100 TPS |
| Peak | 250 TPS |
| Stress | 500 TPS |

The workload mix, customer population, duration and exact
traffic profiles require test-design confirmation.

The 500 TPS stress target remains subject to shared-host
resource feasibility validation.

##### Workload safety

The Workload Controller validates configured limits,
available synthetic accounts and applicable platform
readiness before starting execution.

Automatic safety stops restrict uncontrolled resource
exhaustion or unsafe experiment conditions.

Stopping workload generation prevents new synthetic
requests. It does not cancel already accepted financial
obligations.

#### 2.8.3 Controlled failure-injection architecture

![CC-10A — Controlled experiment initiation](assets/architecture/08-command-centre/CC-10A-experiment-initiation.svg)

![CC-10B — Experiment termination and evidence](assets/architecture/08-command-centre/CC-10B-experiment-termination.svg)

The temporary Experiment Controller coordinates authorized
failure injection through restricted fault adapters.

It records experiment configuration, baseline, execution
status, fault-removal evidence and observed outcomes.

The permanent banking and operational components respond
to actual failure conditions independently of the
Experiment Controller.

##### Scenario implementation mapping

| Scenario | Injection mechanism |
|---|---|
| RS-01 Downstream unavailable | Toxiproxy connectivity interruption |
| RS-02 Downstream latency | Toxiproxy controlled latency |
| RS-03 Traffic surge | k6 controlled workload increase |
| RS-04 Application crash | Restricted container termination |
| RS-05 Database failure | Restricted database termination or isolation |
| RS-06 Messaging backlog | Controlled consumer suspension or slowdown |
| RS-07 Regional outage | Controlled regional resource isolation |
| RS-08 Partial transaction | Controlled response interruption after durable external acceptance |

Application-level test hooks may be used where a specific
partial-transaction boundary cannot be reproduced reliably
through network interruption alone.

Such hooks are restricted to the temporary testing profile
and must be unavailable during steady-state operation.

##### Experiment safety controls

![CC-11 — Experiment safety and termination](assets/architecture/08-command-centre/CC-11-experiment-safety.svg)

| Control | Required behaviour |
|---|---|
| Authorization | Verify operator and scenario permissions |
| Allowlist | Restrict eligible targets and fault types |
| Concurrency | Permit one active resilience experiment |
| Preconditions | Validate baseline and safety conditions |
| Safety timer | Bound permitted fault duration |
| Automatic termination | Remove fault when stop criteria are reached |
| Emergency stop | Provide an independent authorized stop mechanism |
| Fault removal | Verify that injected conditions are removed |
| Evidence | Preserve experiment and recovery records |
| Escalation | Alert when safe fault removal cannot be established |

The Experiment Controller must not receive unrestricted
host or Docker runtime privileges.

Restricted adapters expose only the required allowlisted
operations.

The exact runtime permission boundary, independent
emergency-stop implementation and fault-removal verification
mechanism require implementation validation.

Experiment completion does not automatically establish
business recovery.

Fault removal, technical recovery, business recovery and
incident closure remain separate conditions.

#### 2.8.4 Permanent operational control architecture

![CC-12 — Operational Control Service](assets/architecture/08-command-centre/CC-12-operational-control.svg)

One permanent Operational Control Service contains
four logical coordination capabilities.

| Coordinator | Responsibility |
|---|---|
| Scaling | Application and consumer capacity changes |
| Failover | Database and regional recovery orchestration |
| Recovery | Authorized service-owned recovery operations |
| Assurance | Technical and business validation coordination |

These coordinators are logical modules, not four additional
independently deployed services.

The Operational Control Service receives eligible monitoring
signals and authorized operator commands.

It does not replace local circuit breakers, service-owned
retry policies, Ledger operations or reconciliation logic.

##### Operational command execution

![CC-13 — Authorized operational action sequence](assets/architecture/08-command-centre/CC-13-operational-action-sequence.svg)

| Execution control | Required behaviour |
|---|---|
| Authorization | Validate actor or automated policy identity |
| Eligibility | Validate target, policy and current operation state |
| Readiness | Confirm required dependency and capacity evidence |
| Concurrency | Prevent conflicting actions against the same target |
| Idempotency | Preserve stable action identity across retries |
| Persistence | Record action intent before execution |
| Execution | Invoke restricted runtime or owning-service API |
| Verification | Confirm authoritative operation outcome |
| Audit | Preserve trigger, actor, reason and evidence |
| Visibility | Publish current action status to the Command Centre |

An accepted operational command is not equivalent to a
successfully completed recovery action.

The service tracks execution and validation independently.

If the command outcome is uncertain, the original action
identity is used for verification before any retry.

##### Operational action boundaries

| Action | Owning execution boundary |
|---|---|
| Scale application | Restricted runtime adapter |
| Scale consumer | Authorized consumer-management interface |
| Database promotion | Controlled database failover interface |
| Regional failover | Routing and write-authority coordination |
| Regional failback | Authorized controlled transition |
| Payment retry | Owning product service |
| Financial compensation | Account and Ledger Service |
| Reconciliation | Reconciliation Service |
| Incident closure | Authorized assurance workflow |

Persistent operational action history requires explicit
durability and capacity allocation.

No AI model independently authorizes operational actions.

#### 2.8.5 Removal of the temporary testing runtime

Permanent security posture, incident management, authorized containment, independent audit and continuous assurance remain after testing runtime removal.


![CC-14 — Transition to steady-state operating architecture](assets/architecture/08-command-centre/CC-14-testing-plane-removal.svg)

After successful production validation, the temporary
Simulation and Testing Plane is removed from the active
runtime before Warranty.

| Component | Steady-state treatment |
|---|---|
| k6 runner | Disabled and removed from active runtime |
| Workload Controller | Disabled |
| Experiment Controller | Disabled |
| Toxiproxy fault-injection runtime | Disabled |
| Temporary application test hooks | Disabled or excluded |
| Temporary runtime permissions | Revoked |
| Experiment source and configuration | Retained |
| Workload and experiment evidence | Retained |
| Banking services | Retained |
| External payment network simulators | Retained |
| Observability | Retained |
| Operational Control | Retained |
| Command Centre | Retained |

External payment network simulators remain part of the
banking runtime because they represent the external
dependencies required by GMT and Wire.

They are not classified as removable failure-injection
infrastructure.

##### Steady-state Command Centre

| Module | Warranty capability |
|---|---|
| Executive Overview | Live business and operational visibility |
| Service Topology | Live service and dependency health |
| Observability | Live metrics, logs, traces and alerts |
| Traffic Management | Historical workload evidence, read-only |
| Resilience Experiments | Historical experiment evidence, read-only |
| Recovery and Assurance | Live authorized recovery capabilities |

All six modules remain available.

Traffic generation and failure-injection execution controls
are unavailable in the steady-state runtime.

The backend must reject prohibited testing commands even
if a client attempts to invoke them directly.

##### Transition validation

Before Warranty:

- Stop active synthetic workloads and experiments.
- Verify all injected faults have been removed.
- Preserve required source, configuration and evidence.
- Disable the temporary Docker Compose testing profile.
- Revoke temporary execution permissions.
- Verify normal GMT and Wire processing.
- Verify permanent observability and alerting.
- Verify authorized operational recovery remains available.
- Verify historical experiment and workload evidence.
- Verify prohibited testing commands cannot execute.

The removal of temporary testing infrastructure must not
remove permanent resilience mechanisms or introduce a new
banking dependency.

##### Architecture validation register

| Reference | Outstanding validation |
|---|---|
| CC-V01 | Six-module responsive Command Centre |
| CC-V02 | Shared filters and persistent critical alerts |
| CC-V03 | Authoritative business and telemetry aggregation |
| CC-V04 | Independent technical and business status |
| CC-V05 | Actual authenticated k6 workload generation |
| CC-V06 | Attempted, admitted, accepted and completed measurement |
| CC-V07 | All eight controlled failure-injection mechanisms |
| CC-V08 | Single-experiment concurrency and safety limits |
| CC-V09 | Independent emergency stop and verified fault removal |
| CC-V10 | Restricted runtime permissions |
| CC-V11 | Operational action authorization and idempotency |
| CC-V12 | Durable operational action history |
| CC-V13 | Testing profile removal and permission revocation |
| CC-V14 | Permanent banking and recovery validation after removal |
| CC-V15 | Historical workload and experiment evidence retention |

All Command Centre wireframes remain subject to frontend
implementation, responsive rendering and usability validation.



### 2.9 Security Architecture


[Security Interaction Reference — all 22 flows](assets/architecture/09-security/security-interaction-reference.md)

Security controls protect customer identities, financial
operations, service communication, authoritative data
and privileged operational actions.

The architecture uses lightweight, independently
enforced security controls suitable for the local
simulation environment.

Security is not dependent solely on the API Gateway,
frontend controls or centralized observability.

#### 2.9.1 Identity, authentication and authorization

| Security boundary | Approved design |
| --- | --- |
| Customer identity | Synthetic customer identities |
| Workforce identity | Separate workforce identity domain |
| Identity service | Shared lightweight CIAM implementation |
| Authentication | Direct secured CIAM endpoint |
| Access tokens | Signed JWT with 15-minute lifetime |
| Refresh tokens | Rotating and revocable |
| Password storage | Argon2id password hashing |
| Browser access token | In-memory storage |
| Browser refresh token | Secure HttpOnly cookie |
| Token verification | Local JWT and cached JWKS validation |
| Authorization | Gateway and service-level enforcement |
| Service identity | Independent scoped service credentials |

Customer and workforce identities use distinct token
audiences and authorization policies.

A customer access token must not authorize workforce
operations.

A workforce identity does not automatically receive
customer payment authority.

##### SEC-01 — Customer authentication

![SEC-01 — Customer authentication](assets/architecture/09-security/SEC-01-customer-login.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-01)

##### SEC-02 — Workforce authentication

![SEC-02 — Workforce authentication](assets/architecture/09-security/SEC-02-workforce-login.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-02)

##### SEC-03 — Refresh-token rotation

![SEC-03 — Refresh-token rotation](assets/architecture/09-security/SEC-03-token-renewal.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-03)

##### SEC-04 — Session logout and revocation

![SEC-04 — Session logout and revocation](assets/architecture/09-security/SEC-04-logout.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-04)

##### SEC-05 — Banking access-token validation

![SEC-05 — Banking access-token validation](assets/architecture/09-security/SEC-05-jwt-validation.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-05)

##### SEC-06 — JWKS distribution and key rotation

![SEC-06 — JWKS distribution and key rotation](assets/architecture/09-security/SEC-06-jwks-distribution.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-06)

##### SEC-07 — Customer resource ownership

![SEC-07 — Customer resource ownership](assets/architecture/09-security/SEC-07-customer-resource-authorization.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-07)

##### SEC-08 — Privileged operational authorization

![SEC-08 — Privileged operational authorization](assets/architecture/09-security/SEC-08-workforce-rbac.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-08)

| Role | Permitted scope | Explicit restrictions |
| --- | --- | --- |
| Customer | Own accounts and payments | No workforce or infrastructure access |
| Observer | Authorized operational viewing and investigation | No operational execution |
| Operator | Authorized traffic, experiments, scaling and recovery | No direct balance modification |
| Administrator | Authorized configuration and access administration | Not automatically an Operator |

##### SEC-09 — Identity-service outage isolation

![SEC-09 — Identity-service outage isolation](assets/architecture/09-security/SEC-09-ciam-outage.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-09)

##### CY-03 — Distributed session revocation

![CY-03 — Distributed session revocation](assets/architecture/cybersecurity/CY-03.svg)

Retain 15-minute access JWT and local validation. Revoke session and refresh credentials; propagate durable revocation to every eligible gateway. New instances synchronize before serving; stale revocation state restricts affected authenticated operations.

#### 2.9.2 Network security and service communication

Docker network segmentation represents logical enterprise
security zones.

Customer ingress, private banking services, restricted
data resources, external payment integration and
operational management have distinct access boundaries.

The simulation does not claim implementation of physical
enterprise firewalls or carrier-grade DDoS protection.

| Boundary | Security control |
| --- | --- |
| Customer ingress | HTTPS, ingress validation and simulated edge controls |
| Customer authentication | Direct secured CIAM endpoint |
| Internal services | mTLS and scoped service authorization |
| Data services | TLS, dedicated credentials and restricted networks |
| External integration | Controlled egress and authenticated endpoints |
| Operational management | Restricted interfaces and workforce authorization |

##### SEC-10 — Customer HTTPS connection

![SEC-10 — Customer HTTPS connection](assets/architecture/09-security/SEC-10-customer-tls.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-10)

##### SEC-11 — Internal mutual TLS

![SEC-11 — Internal mutual TLS](assets/architecture/09-security/SEC-11-internal-mtls.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-11)

##### SEC-12 — Internal certificate issuance

![SEC-12 — Internal certificate issuance](assets/architecture/09-security/SEC-12-certificate-authority.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-12)

##### SEC-13 — Certificate rotation and readiness

![SEC-13 — Certificate rotation and readiness](assets/architecture/09-security/SEC-13-certificate-rotation.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-13)

##### SEC-14 — External payment network communication

![SEC-14 — External payment network communication](assets/architecture/09-security/SEC-14-external-network-security.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-14)

##### CY-04 — Service identity isolation

![CY-04 — Service identity isolation](assets/architecture/cybersecurity/CY-04.svg)

Unique certificate and private key per instance; parent service permissions constrain operations. Instance-specific database credentials where feasible. Terminate existing connections on revocation. Ledger independently checks customer, operation, context and idempotency.

#### 2.9.3 Secrets, data protection and credential management

The approved architecture uses simplified local secret
management rather than a dedicated Vault, KMS or HSM.

Docker Compose secrets, restricted host storage, scoped
credentials, protected certificate material and encrypted
backups provide the applicable simulation controls.

Docker Compose secrets alone do not establish encrypted
host storage or enterprise-grade secret management.

##### SEC-15 — Secret provisioning and runtime access

![SEC-15 — Secret provisioning and runtime access](assets/architecture/09-security/SEC-15-secret-provisioning.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-15)

##### SEC-16 — Service-owned database authorization

![SEC-16 — Service-owned database authorization](assets/architecture/09-security/SEC-16-database-access.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-16)

##### SEC-17 — Persistent data protection

![SEC-17 — Persistent data protection](assets/architecture/09-security/SEC-17-data-at-rest.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-17)

##### SEC-18 — Protected backup and restore

![SEC-18 — Protected backup and restore](assets/architecture/09-security/SEC-18-encrypted-backup.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-18)

##### SEC-19 — Controlled service credential rotation

![SEC-19 — Controlled service credential rotation](assets/architecture/09-security/SEC-19-credential-rotation.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-19)

| Protection area | Required treatment |
| --- | --- |
| Passwords | Argon2id hashing |
| Refresh tokens | Protected verifier and rotation |
| Private signing keys | Restricted local secret storage |
| Service private keys | Scoped protected access |
| Database credentials | Dedicated identities and least privilege |
| Messaging | TLS and scoped queue permissions |
| Persistent data | Verified host storage protection |
| Backups | Encryption and integrity verification |
| Telemetry | Redaction and authorized access |
| Financial records | Append-only financial posting history |
| GitHub | Secret scanning and exclusion controls |

Private keys, passwords, access tokens, refresh tokens,
runtime databases and secret-bearing configuration must
not be committed to GitHub.

Configuration templates, synthetic data generators and
approved non-secret provisioning scripts may be retained
in source control.

#### 2.9.4 Security monitoring, investigation and audit

##### SEC-20 — Security event detection

![SEC-20 — Security event detection](assets/architecture/09-security/SEC-20-security-event-detection.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-20)

##### SEC-21 — Security alert escalation and investigation

![SEC-21 — Security alert escalation and investigation](assets/architecture/09-security/SEC-21-security-escalation.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-21)

##### SEC-22 — Privileged action and durable audit

![SEC-22 — Privileged action and durable audit](assets/architecture/09-security/SEC-22-durable-audit.svg)

[Detailed interactions and failure handling](assets/architecture/09-security/security-interaction-reference.md#sec-22)

##### Security severity model

| Event | Initial priority | Treatment |
| --- | --- | --- |
| Financial integrity violation | P0 | Immediate containment and investigation |
| Mandatory screening bypass | P0 | Immediate containment |
| Repeated authentication failures | P1 | Correlate and investigate |
| Unauthorized customer resource access | P1 | Block and investigate |
| Unauthorized privileged operation | P1 | Block and investigate |
| Expired service certificate | P1 | Reject connection and assess impact |
| Certificate approaching expiry | P2 | Initiate controlled rotation |
| Individual invalid JWT | P3 | Reject and record |

Severity may escalate according to observed volume,
affected scope, financial exposure and integrity risk.

The approved observability architecture provides
security signal collection and alerting.

No separate enterprise SIEM platform is introduced.

##### Durable audit coverage

| Audit domain | Required coverage |
| --- | --- |
| Identity | Authentication, renewal, logout and access administration |
| Authorization | Prohibited resource and privileged operations |
| Screening | Compliance, fraud and enhanced-risk decisions |
| Financial operations | Reservations, debits, settlement and compensation |
| Recovery | Retries, reconciliation and controlled replay |
| Infrastructure | Scaling, database promotion, failover and failback |
| Experiments | Authorization, injection, termination and evidence |
| Configuration | Versioned changes and operational overrides |
| Assurance | Investigation, recovery validation and incident closure |

| Audit field | Purpose |
| --- | --- |
| Actor or policy identity | Identify the initiating authority |
| Action identity | Correlate and deduplicate operations |
| Action and target | Establish what was requested |
| Timestamp | Establish event chronology |
| Authorization decision | Establish applicable permission |
| Justification | Record operational reason where required |
| Outcome | Record authoritative execution result |
| Correlation references | Connect supporting transaction and incident evidence |

Required audit records are durable, append-only and
restricted through the applicable service-owned
persistence boundary.

Routine telemetry retention must not delete required
security, financial or operational audit evidence.

Audit durability and authorized retrieval remain
independent of ordinary log availability.

The exact persistent storage allocation and replication
mechanism for operational audit records must be
resolved against the approved recovery-point requirements.

##### Security architecture validation register

| Reference | Outstanding validation |
| --- | --- |
| SEC-V01 | Customer and workforce identity separation |
| SEC-V02 | Credential validation and protected password storage |
| SEC-V03 | Refresh rotation, replay detection and logout |
| SEC-V04 | JWT verification and JWKS freshness |
| SEC-V05 | Signing-key rotation and emergency revocation |
| SEC-V06 | Customer resource ownership and isolation |
| SEC-V07 | Workforce role and privileged action enforcement |
| SEC-V08 | CIAM outage and existing-session continuity |
| SEC-V09 | Customer TLS and internal mutual TLS |
| SEC-V10 | Certificate issuance, rotation and readiness |
| SEC-V11 | External integration and network segmentation |
| SEC-V12 | Scoped secret provisioning and host permissions |
| SEC-V13 | Database and messaging authorization |
| SEC-V14 | Host encryption and protected backups |
| SEC-V15 | Credential rotation and revocation |
| SEC-V16 | Security monitoring and alert escalation |
| SEC-V17 | Durable audit and evidence preservation |
| SEC-V18 | Secret scanning and repository exclusion |
| SEC-V19 | Browser cookie, origin and CSRF controls |
| SEC-V20 | Security overhead under target workload |

Critical security and financial-integrity requirements
cannot be waived to achieve performance or delivery
targets.

All security flows are design-level interaction
specifications. They are not evidence of implemented
or tested security controls.



##### CY-20 — Continuous assurance

![CY-20 — Continuous assurance](assets/architecture/cybersecurity/CY-20.svg)

Ongoing advisories and runtime monitoring; proposed weekly/every-release scans, quarterly formal assessment, annual comprehensive review, immediate critical assessment, risk-based PEN and material-change threat review. Before G2 amend baseline; after G2 formal CR for material changes; emergency authorization and retrospective review; G6 handover. Frequencies and BAU costs provisional.

### 2.10 Deployment, CI/CD & Configuration Management Architecture

#### 2.10.1 Continuous integration and delivery

![DEP-01 — End-to-end CI/CD pipeline](assets/architecture/10-deployment/DEP-01-cicd-pipeline.svg)

Read with CY-17 for signing and independent release verification.

The delivery architecture supports controlled,
repeatable and independently versioned deployment
of banking and supporting components.

| Component | Responsibility |
|---|---|
| Visual Studio Code | Local development and configuration |
| GitHub | Source control, pull requests and version history |
| GitHub Actions | Automated build, test and validation |
| GitHub Container Registry | Versioned container image distribution |
| Release manifest | Approved image digests and configuration versions |
| Docker Compose | Local environment orchestration |
| Deployment Controller | Controlled rollout, verification and recovery |

GitHub-hosted runners execute applicable continuous
integration checks.

Deployment into the local simulation environments
uses authorized local orchestration scripts.

The design does not require exposing the local
Docker runtime to unrestricted remote CI access.

##### CI quality gates

| Quality gate | Required outcome |
|---|---|
| Backend unit test coverage | At least 80% |
| Critical domain test coverage | At least 90% |
| Critical journey regression | 100% pass |
| Security scanning | No unresolved critical vulnerabilities |
| Configuration validation | Pass |
| Migration compatibility | Pass |
| Required release authorization | Recorded |

Component-specific quality gates apply according
to the relevant change scope.

Critical security and financial-integrity failures
block release progression.

##### Immutable release artifacts

Container images are built from identified source
revisions and retained in the approved registry.

The release manifest identifies:

- Source commit.
- Component and image version.
- Immutable image digest.
- Configuration version.
- Applicable database migration version.
- Validation evidence.
- Release and change identity.

Environment promotion uses the same approved image
digest rather than rebuilding different application
artifacts for each environment.

Environment-specific configuration and secrets
remain separate from immutable application images.

##### Environment promotion

![DEP-02 — Controlled environment promotion](assets/architecture/10-deployment/DEP-02-environment-promotion.svg)

| Environment | Primary purpose |
|---|---|
| DEV | Component development and local validation |
| SIT | Integrated banking and platform validation |
| PRE-PROD | Performance, resilience, security and release readiness |
| PROD | Approved operational simulation baseline |

The four environments represent logically separated
execution contexts on the same physical Mac.

They are operated sequentially where required to
preserve the approved resource envelope.

Each environment uses appropriately isolated
configuration, credentials, networks and data.

The design does not claim four physically independent
enterprise environments.

A failed promotion gate requires remediation and
appropriate revalidation before further progression.

Production deployment requires explicit program
release authorization.

##### CY-17 — Secure delivery pipeline

![CY-17 — Secure delivery pipeline](assets/architecture/cybersecurity/CY-17.svg)

Application Engineering SAST/SCA; DevOps DAST, image and secret scanning; InfoSec PEN and clearance. Candidates Bandit/Semgrep, Trivy, ZAP, Gitleaks, Cosign, Checkov. Verify digest, signature, provenance, SBOM and mandatory assessments; zero unresolved critical vulnerabilities. Trusted rollback and deployed inventory.

##### CY-18 — CI/CD identity boundaries

![CY-18 — CI/CD identity boundaries](assets/architecture/cybersecurity/CY-18.svg)

Separate permissions; short-lived credentials where supported; protected environments and workflow changes; untrusted branch restrictions; restricted runner egress subject to feasibility. Build cannot independently authorize deployment or manipulate verification evidence.

##### CY-19 — Emergency release suspension

![CY-19 — Emergency release suspension](assets/architecture/cybersecurity/CY-19.svg)

CYB-11 uses synthetic isolated credentials. Suspend affected publishing, promotion and configuration via independent administrative path. Banking continues only if independently trusted. Distinct from CYB-05 untrusted artifact. Restore and verify delivery before resumption.

#### 2.10.2 Controlled deployment and rollback

##### Rolling deployment sequence

![DEP-03 — Rolling application deployment](assets/architecture/10-deployment/DEP-03-rolling-deployment.svg)

The deployment mechanism uses lightweight local
orchestration rather than Kubernetes or a dedicated
enterprise deployment platform.

Deployment occurs in controlled batches.

| Step | Required control |
|---|---|
| Pre-deployment | Validate current health and available capacity |
| Drain | Remove target instance from new traffic |
| In-flight work | Complete or safely preserve accepted operations |
| Replacement | Start the approved immutable image |
| Readiness | Validate dependencies and security configuration |
| Registration | Admit only eligible instances into routing |
| Verification | Validate technical and business outcomes |
| Progression | Continue only when required checks pass |

Deployment must not reduce healthy processing
capacity below the applicable safety threshold.

Singleton services may require temporary additional
instances to support rolling replacement.

Where temporary capacity is unavailable, the
deployment must be blocked or follow an explicitly
authorized maintenance strategy.

##### Component deployment treatment

| Component | Deployment approach |
|---|---|
| Gateway | Rolling replacement and load-balancer readiness |
| GMT and Wire | Rolling replacement with transaction-state verification |
| Shared banking services | Controlled replacement according to dependency impact |
| Asynchronous consumers | Drain or safely relinquish in-flight message ownership |
| PostgreSQL | Controlled compatible migration and replication-aware changes |
| Regional infrastructure | Standby-first validation where applicable |
| Observability | Controlled replacement without blocking banking |
| Operational Control | Preserve action state and prevent conflicting execution |

Consumer shutdown must preserve durable message
ownership and redelivery semantics.

An interrupted consumer must not cause duplicate
financial processing.

##### Deployment validation and rollback

![DEP-04 — Deployment verification and safe rollback](assets/architecture/10-deployment/DEP-04-deployment-rollback.svg)

| Validation dimension | Required evidence |
|---|---|
| Service health | Required instances available and eligible |
| Security | Valid certificates, credentials and authorization |
| Performance | Applicable latency and error criteria |
| Dependencies | Required service and data readiness |
| Banking | Critical customer journeys functioning |
| Financial integrity | No duplicate, lost or inconsistent accepted operations |
| Observability | Required visibility and alerting |
| Change impact | Recorded technical and business effects |

Failed validation halts further rollout.

Automatic application rollback is permitted only
where the previous image remains compatible,
trusted and operationally safe.

Rollback restores the approved previous immutable
application image and compatible configuration.

Rollback does not automatically reverse database
transactions or restore historical financial data.

If safe rollback is unavailable, the affected
operation is contained and a controlled
roll-forward or recovery strategy is assessed.

##### Deployment performance targets

| Measure | Approved target |
|---|---:|
| Application deployment | Within 2 minutes |
| Application rollback | Within 2 minutes |
| Environment setup | Within 15 minutes, excluding downloads |

These are validation targets rather than
demonstrated execution results.

Database migration duration is measured separately
from the application deployment target.

The precise deployment measurement boundary and
batch-size assumptions require confirmation in
the Integrated Test Strategy.

##### Change and availability integration

Every controlled deployment receives a Change ID.

The change registry records the planned and actual
execution windows, affected components, deployment
outcome, rollback status and observed impact.

Change-related availability impact is classified
through the SLO Engine defined in Section 2.7.

A failed deployment or maintenance overrun is not
automatically excluded from operational error-budget
consumption.

#### 2.10.3 Configuration management architecture

![CFG-01 — Versioned configuration architecture](assets/architecture/10-deployment/CFG-01-configuration-architecture.svg)

Configuration is externalized from application
source code and maintained as versioned desired state.

The deployment mechanism includes lightweight
configuration coordination.

This is a logical capability, not an additional
independently deployed enterprise configuration platform.

##### Configuration domains

| Domain | Representative configuration |
|---|---|
| Admission | Rate limits, concurrency and throttling |
| Resilience | Timeouts, retries and circuit breakers |
| Capacity | Scaling limits, cooldown and readiness |
| Regional routing | Eligibility and failover policies |
| Compliance | Mandatory screening policies |
| Fraud and risk | Thresholds, velocity and enhanced screening |
| FX | Quote validity, refresh and pricing policy |
| Settlement | Product windows and processing calendars |
| Messaging | Consumer limits, retry and recovery policies |
| Observability | Alert thresholds and SLO measurement |
| Security | Token policy, trust references and access controls |

Sensitive credential values are not stored in
tracked YAML configuration.

Configuration references the protected secret
material described in Section 2.9.

##### Configuration validation

| Validation | Purpose |
|---|---|
| Schema | Reject malformed configuration |
| Type and range | Reject invalid values |
| Dependency | Confirm compatible related settings |
| Safety | Prevent prohibited financial or operational behaviour |
| Authorization | Confirm permitted change authority |
| Version | Establish intended configuration identity |

Examples of prohibited changes include disabling
mandatory screening, removing required write-safety
controls or introducing conflicting retry ownership.

##### Progressive configuration rollout

![CFG-02 — Configuration rollout and drift detection](assets/architecture/10-deployment/CFG-02-configuration-rollout.svg)

Configuration changes follow an authorized,
versioned rollout process.

Changes are applied to selected eligible targets,
validated and progressively expanded.

Failed validation stops further rollout and
initiates restoration of a safe last-known-good
configuration where applicable.

The exact configuration domains supporting hot
reload versus controlled restart remain
implementation validation items.

##### Configuration drift

| State | Definition |
|---|---|
| Desired state | Approved versioned configuration |
| Effective state | Configuration actually enforced by the runtime |
| Authorized override | Recorded temporary deviation |
| Unexpected drift | Unapproved difference from intended effective state |

The platform compares desired and effective
configuration versions and applicable values.

Unexpected drift is surfaced through the
Command Centre.

An authorized override must include:

- Authorized actor.
- Target and affected policy.
- Justification.
- Previous and replacement values.
- Effective time and expiry.
- Applicable safety checks.
- Audit and change references.

Override expiry must not blindly restore a
configuration that has become unsafe or obsolete.

Configuration reconciliation requires applicable
authorization and validation.

A drift alert does not independently authorize
unrestricted runtime configuration changes.

#### 2.10.4 Database migration and schema evolution

##### Service-owned migration lifecycle

![DBM-01 — Database schema migration lifecycle](assets/architecture/10-deployment/DBM-01-schema-migration-lifecycle.svg)

Each PostgreSQL database remains owned by its
respective banking or supporting service.

Alembic manages versioned schema migrations.

Migrations execute through dedicated authorized
jobs rather than uncontrolled concurrent
application startup processes.

| Migration control | Required behaviour |
|---|---|
| Ownership | Migration belongs to the owning service |
| Versioning | Migration scripts retained in GitHub |
| Serialization | Prevent conflicting concurrent migration execution |
| Compatibility | Preserve supported application versions |
| Backup | Verify applicable recoverability evidence |
| Data migration | Controlled and observable batch execution |
| Integrity | Validate constraints and financial consistency |
| Recovery | Use compatible rollback or controlled roll-forward |

A migration must not bypass authoritative service
ownership or financial-integrity controls.

##### Expand, migrate and contract

![DBM-02A — Compatible schema expansion](assets/architecture/10-deployment/DBM-02A-schema-expansion.svg)

![DBM-02B — Data migration and contraction](assets/architecture/10-deployment/DBM-02B-data-migration.svg)

| Stage | Design |
|---|---|
| Expand | Introduce backward-compatible schema changes |
| Deploy | Introduce compatible application version |
| Migrate | Backfill or transform existing records safely |
| Validate | Confirm data, constraints and business integrity |
| Compatibility window | Retain support for eligible previous version |
| Contract | Remove obsolete schema only after authorization |

For example, a new payment lifecycle field may be
introduced without immediately removing the
existing field used by the previous application
version.

The migration must define compatible read and write
behaviour throughout the transition.

Data backfill must account for concurrent banking
updates and avoid overwriting newer authoritative
records.

The migration mechanism must verify applicable
replication and standby compatibility before
regional promotion is permitted.

##### Migration recovery policy

| Failure | Required response |
|---|---|
| Migration precondition fails | Block migration |
| Schema expansion fails | Stop and assess transactional outcome |
| Application deployment fails | Restore compatible previous application |
| Backfill fails | Resume or remediate using stable migration state |
| Integrity validation fails | Contain affected operations and investigate |
| Contract migration fails | Assess safe roll-forward or compatible recovery |

Destructive schema contraction requires separate
authorization after the applicable rollback window.

Database backup restoration must not silently
discard acknowledged financial records.

Where application rollback is incompatible with
the current database state, recovery requires a
controlled compatible roll-forward strategy.

##### Migration evidence

The owning service records:

- Migration version and source revision.
- Start and completion timestamps.
- Target database and environment.
- Applicable backup reference.
- Schema compatibility evidence.
- Migrated record counts.
- Validation and reconciliation results.
- Failure and recovery outcomes.

##### Architecture validation register

| Reference | Outstanding validation |
|---|---|
| DEP-V01 | Automated CI quality gates |
| DEP-V02 | Immutable image and release-manifest integrity |
| DEP-V03 | Logical environment isolation |
| DEP-V04 | Controlled environment promotion |
| DEP-V05 | Rolling deployment and connection draining |
| DEP-V06 | Consumer shutdown and message ownership |
| DEP-V07 | Deployment capacity and readiness checks |
| DEP-V08 | Safe application rollback |
| DEP-V09 | Deployment, rollback and setup timing |
| DEP-V10 | Change registry and availability correlation |
| CFG-V01 | Versioned configuration and schema validation |
| CFG-V02 | Progressive configuration rollout |
| CFG-V03 | Safe last-known-good restoration |
| CFG-V04 | Effective-state and drift detection |
| CFG-V05 | Authorized override and expiry controls |
| DBM-V01 | Service-owned migration serialization |
| DBM-V02 | Backward-compatible schema expansion |
| DBM-V03 | Concurrent-write-safe data migration |
| DBM-V04 | Financial integrity and migration reconciliation |
| DBM-V05 | Safe migration recovery and contract authorization |
| DBM-V06 | Replication and standby migration compatibility |

The delivery architecture remains subject to
implementation and integrated validation.

No application development or production
deployment is authorized by this architecture
documentation alone.



### 2.11 Technology Stack, Infrastructure Sizing & Capacity Feasibility

#### 2.11.1 Infrastructure constraints and feasibility

The architecture is designed for a constrained
single-host simulation environment.

| Infrastructure resource | Planning baseline |
|---|---|
| Physical host | Apple Silicon M1 Mac |
| Physical memory | 16 GiB (verified) |
| Physical logical CPUs | 8 |
| Docker CPU allocation | 8 CPUs (previous baseline; reconfirm) |
| Docker memory allocation | 7,934.289 MiB (8,319,705,088 bytes) |
| Available disk space at assessment | 86 GiB available (December 13, 2026) |
| Deployment platform | Docker Compose |
| Regional model | Two logical simulated regions |
| Environment model | Sequential logical environments |

Host resource availability must be revalidated
before implementation benchmarking.

##### Initial and optimized memory estimates

![CAP-02 — Initial and optimized memory feasibility](assets/architecture/11-capacity/CAP-02-memory-feasibility.svg)

Revised base runtime estimate following the Grafana allocation increase; excludes the 416 MiB cybersecurity increment. The historical optimized estimate was 6,816 MiB. The current combined envelope is CY-21 (7,616 MiB).

| Measure | Estimated memory |
|---|---:|
| Initial architecture estimate | 9,728 MiB |
| Docker memory allocation | 7,934.289 MiB |
| Initial capacity shortfall | 1,793.711 MiB |
| Optimized architecture estimate | 7,200 MiB |
| Estimated remaining headroom | 734.289 MiB |

The initial estimate exceeded the Docker memory
allocation.

The optimized design reduces the estimated
runtime footprint by 2,912 MiB.

This represents an approximately 29.9 percent
reduction from the initial estimate.

These values are provisional engineering
estimates, not measured container consumption.

##### Approved optimization strategy

| Optimization | Intended benefit |
|---|---|
| Lightweight Python workers | Reduce application process overhead |
| Bounded database connection pools | Reduce connection-related memory pressure |
| Warm standby allocation | Avoid unnecessary standby application replicas |
| Controlled telemetry resources | Limit ingestion and storage overhead |
| ARM64-compatible images | Avoid unnecessary emulation overhead |
| Sequential environments | Avoid concurrent environment duplication |
| Temporary testing profile | Remove testing resources before Warranty |
| Shared logical capabilities | Avoid unnecessary independently deployed services |

Optimization must not remove mandatory
financial-integrity, security, recovery or
resilience scenario requirements.

The two simulated regions remain on the same
physical host.

This design cannot demonstrate protection
against complete physical-host loss.

#### 2.11.2 Component inventory and resource allocation

##### Regional application allocation

![CAP-04 — Regional application instance allocation](assets/architecture/11-capacity/CAP-04-regional-instance-allocation.svg)

The provisional application allocation contains
15 active-region instances, 11 standby-region
instances and three shared instances.

These figures cover the banking and routing
components listed below.

Supporting data, observability, operational
and testing allocations are recorded separately.

##### Banking and routing instance allocation

| Component | Active | Standby | Shared | MiB per instance | Total MiB |
|---|---:|---:|---:|---:|---:|
| Global Router | 0 | 0 | 1 | 32 | 32 |
| Regional Load Balancer | 1 | 1 | 0 | 32 | 64 |
| API Gateway | 2 | 1 | 0 | 64 | 192 |
| Internal Load Balancer | 1 | 1 | 0 | 32 | 64 |
| CIAM | 1 | 1 | 0 | 96 | 192 |
| GMT Service | 2 | 1 | 0 | 96 | 288 |
| Wire Service | 2 | 1 | 0 | 96 | 288 |
| Account and Ledger | 2 | 1 | 0 | 96 | 288 |
| Compliance | 1 | 1 | 0 | 96 | 192 |
| Fraud and Risk | 1 | 1 | 0 | 96 | 192 |
| FX and Pricing | 1 | 1 | 0 | 96 | 192 |
| Reconciliation | 1 | 1 | 0 | 96 | 192 |
| GMT Network Simulator | 0 | 0 | 1 | 96 | 96 |
| Wire Network Simulator | 0 | 0 | 1 | 96 | 96 |
| **Total** | **15** | **11** | **3** | — | **2,368** |

##### Data and messaging allocation

| Component | Allocation units | MiB per unit | Total MiB |
|---|---:|---:|---:|
| PostgreSQL primaries | 10 | 96 | 960 |
| PostgreSQL replicas | 7 | 96 | 672 |
| Redis instances | 2 | 64 | 128 |
| **Subtotal** | — | — | **1,760** |

##### Observability allocation

| Component | Allocation units | MiB per unit | Total MiB |
|---|---:|---:|---:|
| OpenTelemetry Collector | 1 | 128 | 128 |
| Prometheus | 1 | 256 | 256 |
| Loki | 1 | 256 | 256 |
| Tempo | 1 | 256 | 256 |
| Grafana | 1 | 512 | 512 |
| Alertmanager | 1 | 64 | 64 |
| SLO Engine | 1 | 128 | 128 |
| Exporters and watchdog allocation | 1 | 128 | 128 |
| **Subtotal** | — | — | **1,728** |

##### Operational and testing allocation

| Component | Allocation units | MiB per unit | Total MiB |
|---|---:|---:|---:|
| Customer Banking Frontend | 1 | 32 | 32 |
| Command Centre Frontend | 1 | 32 | 32 |
| Command Centre Backend | 1 | 128 | 128 |
| Operational Control Service | 1 | 128 | 128 |
| Deployment Controller | 1 | 64 | 64 |
| Workload Controller | 1 | 64 | 64 |
| Experiment Controller | 1 | 64 | 64 |
| k6 runner | 1 | 256 | 256 |
| Toxiproxy | 1 | 64 | 64 |
| **Subtotal** | — | — | **832** |

##### Consolidated provisional allocation

| Runtime category | Estimated MiB | Share of Docker allocation |
|---|---:|---:|
| Banking and routing | 2,368 | 29.8% |
| Data and messaging | 1,760 | 22.2% |
| Observability | 1,728 | 21.8% |
| Operations and testing | 832 | 10.5% |
| Runtime and security | 512 | 6.5% |
| Cybersecurity incremental allocation | 416 | 5.2% |
| **Total estimated runtime** | **7,616** | **96.0%** |
| **Remaining estimated headroom** | **318.289** | **4.0%** |
| **Docker allocation** | **7,934.289** | **100%** |

![CAP-03 — Consolidated runtime memory allocation](assets/architecture/11-capacity/CAP-03-runtime-memory-distribution.svg)

Historical pre-cybersecurity allocation; CY-21 supersedes this figure.

The additional 512 MiB allocation represents
provisional runtime and security overhead.

Allocation units do not necessarily correspond
one-to-one with physical containers.

For example, exporters and watchdog capabilities
may require multiple processes or containers.

The detailed Compose deployment inventory remains
an implementation deliverable.

##### Data replication allocation

The optimized estimate includes ten PostgreSQL
primaries and seven PostgreSQL replicas.

The seven proposed replicated database boundaries
are:

| Database boundary | Proposed replication |
|---|---|
| GMT | Synchronous durability |
| Wire | Synchronous durability |
| Account and Ledger | Synchronous durability |
| Compliance | Synchronous durability |
| Fraud and Risk | Synchronous durability |
| GMT Network Simulator | Synchronous durability |
| Wire Network Simulator | Synchronous durability |

The CIAM, FX and Reconciliation databases require
further assessment against applicable protected
data and recovery requirements.

The seven-replica estimate does not establish
that every zero-RPO requirement is satisfied.

##### Outstanding resource allocation gaps

| Area | Outstanding design and validation |
|---|---|
| PostgreSQL | Validate aggressive 96 MiB per-instance estimate |
| Durable messaging | Establish Redis Streams durability and replication footprint |
| Redis | Confirm independent capacity for admission and messaging responsibilities |
| Operational persistence | Allocate durable action, audit and incident storage |
| SLO persistence | Allocate availability and change-history storage |
| Security | Validate certificate, proxy and protected storage overhead |
| Telemetry | Validate full trace coverage and retention footprint |
| Failover | Measure transient resource consumption during promotion |
| Deployment | Measure temporary rolling-replacement capacity |
| Runtime overhead | Verify completeness of the 512 MiB allowance |

No unallocated capability is assumed to have
zero resource consumption.

The 7,200 MiB estimate must be revised when
these allocations are established.

The approved design is not a demonstrated
capacity baseline.

#### 2.11.3 Approved technology stack

![CAP-01 — Technology stack architecture](assets/architecture/11-capacity/CAP-01-technology-stack.svg)

##### Application and domain technologies

| Technology | Responsibility |
|---|---|
| React | Customer and operational user interfaces |
| TypeScript | Typed frontend implementation |
| Python | Banking and supporting service implementation |
| FastAPI | Application and operational APIs |
| Pydantic | Request, response and configuration validation |
| SQLAlchemy | Service-owned database interaction |

##### Persistence and infrastructure

| Technology | Responsibility |
|---|---|
| PostgreSQL | Authoritative relational persistence |
| Alembic | Versioned service-owned database migrations |
| Redis | Rate limiting and applicable shared transient state |
| Redis Streams | Durable asynchronous messaging design |
| HAProxy Community | Global and regional traffic-routing simulation |
| FastAPI Gateway | Banking API routing and admission controls |
| Docker Compose | Local container orchestration |

Redis Streams durability depends on the
configured persistence, acknowledgement,
replication and recovery policies.

Redis Streams selection alone does not establish
zero acknowledged-message loss.

##### Security technologies

| Technology | Responsibility |
|---|---|
| JWT | Signed access tokens |
| JWKS | Public verification-key distribution |
| Argon2id | Protected password hashing |
| OpenSSL | Local certificate and trust provisioning |
| Docker Compose secrets | Scoped runtime secret access |
| TLS and mTLS | Protected customer and service communication |

##### Observability technologies

| Technology | Responsibility |
|---|---|
| OpenTelemetry | Instrumentation and telemetry collection |
| Prometheus | Metrics and rule evaluation |
| Loki | Structured log storage |
| Tempo | Distributed trace storage |
| Grafana | Engineering visualization |
| Alertmanager | Metrics-based alert routing |
| Server-Sent Events | Live Command Centre updates |

##### Simulation, testing and delivery

| Technology | Responsibility |
|---|---|
| k6 | Actual authenticated banking workload generation |
| Toxiproxy | Controlled network failure injection |
| Pytest | Backend and domain testing |
| Playwright | Browser-based customer journey testing |
| GitHub | Source control and governance artifacts |
| GitHub Actions | Continuous integration |
| GitHub Container Registry | Versioned image distribution |
| Visual Studio Code | Local engineering workspace |

##### Technology selection rationale

| Decision | Rationale |
|---|---|
| Python and FastAPI | Lightweight implementation and modular service boundaries |
| PostgreSQL | Transactional integrity and relational financial records |
| Redis Streams | Reduced infrastructure footprint compared with a separate large messaging platform |
| HAProxy | Lightweight configurable traffic management |
| OpenTelemetry stack | Correlated metrics, logs and traces |
| Docker Compose | Manageable single-host deployment |
| GitHub-based delivery | Versioned source, configuration and validation evidence |

The technology stack prioritizes architectural
learning, operational realism and manageable
local infrastructure.

##### Technologies excluded from the baseline

| Technology or capability | Treatment |
|---|---|
| Kubernetes | Not required for the local deployment model |
| Kafka | Not included in the approved messaging baseline |
| Service mesh | Direct service security and resilience controls instead |
| Vault | Simplified local secret management |
| Cloud KMS and HSM | Outside approved simulation scope |
| Elasticsearch | Loki selected for log aggregation |
| Public cloud infrastructure | Not required for the baseline |
| AI-driven operational decisions | Not included |

These exclusions reduce implementation and
operational complexity.

They do not remove the underlying security,
durability or recovery requirements.

##### Licensing and cost assumptions

The technology baseline intends to use
community, open-source or applicable free-use
editions.

Redis 8 may be used under its applicable
AGPL licensing option, subject to version
and license confirmation.

Docker Desktop personal-use eligibility,
GitHub usage limits, container registry
allowances and applicable tool licenses
require verification before implementation.

The expected incremental software licensing
cost is CAD 0 under the personal simulation
usage assumptions.

This is a planning assumption, not a
verified licensing assessment or enterprise
production cost estimate.

Exact technology versions and image digests
will be established through implementation
configuration and release manifests.

#### 2.11.4 Capacity validation and remediation strategy

##### Incremental benchmarking

![CAP-05 — Incremental capacity validation](assets/architecture/11-capacity/CAP-05-incremental-capacity-validation.svg)

Capacity feasibility is validated incrementally
rather than deploying the complete architecture
before measuring its resource consumption.

| Stage | Validation scope |
|---|---|
| 1 | Host and Docker resource baseline |
| 2 | Core infrastructure and persistence |
| 3 | Banking services and critical customer journeys |
| 4 | Observability and operational controls |
| 5 | Regional standby and database replication |
| 6 | Complete runtime resource footprint |
| 7 | Sustained 100 TPS workload |
| 8 | Peak 250 TPS workload |
| 9 | Stress 500 TPS workload |
| 10 | All 19 operational and cybersecurity scenarios |

Each stage requires applicable resource,
performance, security and financial-integrity
checks before progression.

The initial infrastructure and banking
benchmarks are early execution milestones.

##### Resource validation thresholds

| Measure | Normal workload | Peak workload |
|---|---:|---:|
| Docker memory utilization | At most 80% | At most 90% |
| Docker CPU utilization | At most 70% | At most 85% |
| Remaining host disk space | At least 20 GB | At least 20 GB |
| Out-of-memory termination | Zero | Zero |
| Financial data loss | Zero | Zero |
| Unintended telemetry loss | Zero | Zero |

The approved 500 TPS stress workload must
demonstrate controlled degradation, safe
containment and recovery.

Financial-integrity and mandatory security
requirements remain applicable during stress.

Telemetry recovery-point and payment trace
coverage requirements remain applicable
according to their defined measurement scope.

##### Estimated allocation versus utilization thresholds

The revised estimate is 7,616 MiB (96.0%); actual consumption is unmeasured.

| Measure | MiB |
|---|---:|
| Normal limit (whole MiB) | 6,347 |
| Peak limit (whole MiB) | 7,140 |
| Revised estimate | 7,616 |
| Reduction for normal | 1,269 |
| Reduction for peak | 476 |

Additional cybersecurity storage is provisionally 20 GB (18.6 GiB). With a conservative 20 GiB free reserve, 47.4 GiB remains before other allocations.

The narrow estimated margin and outstanding
resource allocation gaps establish a material
capacity feasibility risk.

##### Benchmark evidence

| Evidence | Required measurement |
|---|---|
| Memory | Per-container and aggregate working-set consumption |
| CPU | Per-component and aggregate utilization |
| Disk | Persistent volumes, WAL, telemetry and remaining capacity |
| Connections | Application and database pool pressure |
| Throughput | Attempted, admitted, accepted and completed rates |
| Latency | Applicable P50, P95 and P99 measurements |
| Errors | Technical failures, throttling and timeout rates |
| Messaging | Queue depth, lag and oldest-message age |
| Replication | Lag, durability and promotion readiness |
| Telemetry | Ingestion latency, coverage, loss and overhead |
| Recovery | Independent technical and business recovery |
| Integrity | Duplicate, lost and inconsistent financial operations |

Benchmark evidence must identify the runtime
configuration, workload profile, measurement
duration and applicable component versions.

##### Capacity remediation sequence

![CAP-06 — Capacity remediation decision flow](assets/architecture/11-capacity/CAP-06-capacity-remediation.svg)

Remediation follows the approved order:

1. Tune application workers and connection pools.
2. Tune database and telemetry resource usage.
3. Optimize standby and temporary runtime allocation.
4. Assess safe Docker resource adjustments.
5. Assess physical deployment consolidation.
6. Escalate material constraints for explicit approval.

Physical consolidation may reduce process
overhead but must preserve approved logical
ownership and required failure isolation.

Any material architectural deviation requires
documented assessment and approval.

Performance targets, security controls,
financial-integrity requirements and mandatory
resilience scenarios must not be silently
removed to achieve capacity feasibility.

##### Capacity and feasibility risks

| Risk | Initial rating | Required treatment |
|---|---|---|
| Shared-host memory capacity | High | Early incremental benchmarking |
| Zero-RPO feasibility | High | Validate persistence, replication and acknowledgement |
| Delivery effort | High | Prioritize dependency-driven implementation |
| Full trace coverage under stress | Medium-High | Measure instrumentation and ingestion overhead |
| ARM64 image compatibility | Medium | Validate pinned images and dependencies |

Risk ratings remain subject to the integrated
program risk assessment.

Architecture approval does not close these
risks or establish demonstrated feasibility.

##### Architecture validation register

| Reference | Outstanding validation |
|---|---|
| CAP-V01 | Host and Docker resource baseline |
| CAP-V02 | Component-level measured memory consumption |
| CAP-V03 | PostgreSQL instance and connection-pool feasibility |
| CAP-V04 | Durable messaging resource and recovery allocation |
| CAP-V05 | Operational, SLO and audit persistence allocation |
| CAP-V06 | ARM64 compatibility |
| CAP-V07 | Sustained 100 TPS workload |
| CAP-V08 | Peak 250 TPS workload |
| CAP-V09 | Stress 500 TPS controlled degradation |
| CAP-V10 | Full payment trace coverage |
| CAP-V11 | Regional failover and transient resource consumption |
| CAP-V12 | Rolling deployment resource consumption |
| CAP-V13 | Persistent storage growth and retention |
| CAP-V14 | Testing-plane removal resource savings |
| CAP-V15 | Applicable software licensing and usage limits |

All capacity estimates remain provisional
until supported by execution evidence.

No approved requirement is relaxed by the
technology or capacity assessment.



### 2.12 Architecture Review, Decision Register & Requirements Traceability

##### CY-21 — Revised capacity envelope

![CY-21 — Revised capacity envelope](assets/architecture/cybersecurity/CY-21.svg)

Provisional utilization 96.0%, headroom 318.289 MiB; exceeds 90% peak and 80% normal targets. Reduce at least 476 MiB for peak and 1,269 MiB for normal using whole-MiB limits. Additional storage placeholder 20 GB; validate retention, backup workspace and free disk. No new permanent container target; on-demand scans outside runtime. ARM64, CPU, latency and GitHub feature feasibility pending.

#### 2.12.1 Architecture decision register

The following register consolidates the approved
architecture decisions established during Planning.

Architecture decision approval establishes the
intended design. It does not establish implementation
completion, demonstrated feasibility or production readiness.

| Decision ID | Architecture decision | Reference | Status |
|---|---|---|---|
| ADR-001 | Four-plane architecture with removable testing runtime and cross-cutting cybersecurity | 2.1 | Approved |
| ADR-002 | Separation of application, domain and infrastructure layers | 2.1–2.2 | Approved |
| ADR-003 | Eleven independently deployable banking service boundaries | 2.2 | Approved |
| ADR-004 | Shared authoritative Account and Ledger Service | 2.2–2.4 | Approved |
| ADR-005 | Mandatory compliance and baseline fraud screening | 2.2 | Approved |
| ADR-006 | Conditional enhanced screening and cross-product risk assessment | 2.2 | Approved |
| ADR-007 | Shared FX and pricing capability with protected quote validity | 2.2 | Approved |
| ADR-008 | Shared reconciliation capability with product-specific processing | 2.2 | Approved |
| ADR-009 | Hybrid synchronous and asynchronous GMT processing | 2.3 | Approved |
| ADR-010 | Asynchronous Wire submission and settlement | 2.3 | Approved |
| ADR-011 | Independent Bank ACK, Network ACK and settlement confirmation | 2.3 | Approved |
| ADR-012 | Financial commitment before external payment submission | 2.3–2.4 | Approved |
| ADR-013 | Compensating financial entries for confirmed unsuccessful payments | 2.3–2.4 | Approved |
| ADR-014 | Verification before retrying uncertain external outcomes | 2.3 | Approved |
| ADR-015 | Single retry ownership for each operation | 2.3 | Approved |
| ADR-016 | Service-owned authoritative databases | 2.4 | Approved |
| ADR-017 | Separate product clearing accounts within the shared ledger | 2.4 | Approved |
| ADR-018 | Atomic funds reservation and concurrent balance protection | 2.4 | Approved |
| ADR-019 | Transactional outbox and idempotent message consumption | 2.4 | Approved |
| ADR-020 | Persistent end-to-end idempotency controls | 2.4 | Approved |
| ADR-021 | Criticality-based database replication | 2.4 | Approved |
| ADR-022 | Active-passive simulated regional architecture | 2.5 | Approved |
| ADR-023 | Segmented customer, application, data and management networks | 2.5 | Approved |
| ADR-024 | Independent horizontal application and consumer scaling | 2.5 | Approved |
| ADR-025 | Operational and security-readiness-gated automatic and authorized manual failover | 2.5 | Approved |
| ADR-026 | Controlled manual regional failback | 2.5 | Approved |
| ADR-027 | Distributed resilience controls with centralized coordination | 2.6 | Approved |
| ADR-028 | Eight operational and eleven cybersecurity scenarios; 57 valid formal executions | 2.6 | Approved |
| ADR-029 | Independent technical, business, financial and security recovery assurance | 2.6 | Approved |
| ADR-030 | OpenTelemetry-based observability architecture | 2.7 | Approved |
| ADR-031 | Persistent transaction correlation across multiple traces | 2.7 | Approved |
| ADR-032 | Event-driven operational and cybersecurity detection, correlation and alerting | 2.7 | Approved |
| ADR-033 | Persistent SLO and error-budget measurement | 2.7 | Approved |
| ADR-034 | Banking independence from telemetry availability | 2.7 | Approved |
| ADR-035 | Six-module Command Centre with persistent security posture and logical Security Assurance | 2.8 | Approved |
| ADR-036 | Actual authenticated k6 workload generation | 2.8 | Approved |
| ADR-037 | Restricted and controlled failure injection | 2.8 | Approved |
| ADR-038 | Permanent Operational Control Service with authorized targeted containment | 2.8 | Approved |
| ADR-039 | Removal of temporary testing runtime before Warranty | 2.8 | Approved |
| ADR-040 | Separate customer and workforce identity domains | 2.9 | Approved |
| ADR-041 | Local JWT validation, trusted JWKS and durable distributed session revocation | 2.9 | Approved |
| ADR-042 | TLS, instance-specific mutual TLS identity, scoped authorization and targeted credential revocation | 2.9 | Approved |
| ADR-043 | Simplified protected local secret management | 2.9 | Approved |
| ADR-044 | Independently protected durable mandatory security and operational audit | 2.9 | Approved |
| ADR-045 | Trusted GitHub CI/CD, immutable artifacts, separated identities and independent release verification | 2.10 | Approved |
| ADR-046 | Controlled rolling deployment and compatible rollback | 2.10 | Approved |
| ADR-047 | Versioned configuration and drift detection | 2.10 | Approved |
| ADR-048 | Service-owned expand-migrate-contract schema evolution | 2.10 | Approved |
| ADR-049 | Lightweight approved technology stack | 2.11 | Approved |
| ADR-050 | Provisional optimized resource allocation including cybersecurity overhead | 2.11 | Approved |
| ADR-051 | Incremental capacity benchmarking and remediation including security overhead | 2.11 | Approved |

The decision identifiers are consolidated documentation
references assigned for architecture traceability.

Implementation mechanisms, configuration values and
measured outcomes remain subject to the applicable
validation activities.

Material deviations require documented assessment
and Program Owner approval.

##### Cybersecurity decision reconciliation — review candidate

Original ADR IDs retained. Proposed extensions and new ADR-052–054 require final review; this crosswalk is not implementation evidence.

| Candidate | Decision | Canonical reference |
|---|---|---|
| CY-ADR-01 | Four planes | ADR-001 |
| CY-ADR-02 | Logical assurance module | ADR-035 |
| CY-ADR-03 | Reuse observability | ADR-030 |
| CY-ADR-04 | Async detection | ADR-030 |
| CY-ADR-05 | OCS execution | ADR-038 |
| CY-ADR-06 | Explicit access | ADR-023 |
| CY-ADR-07 | Independent assurance | ADR-029 |
| CY-ADR-08 | Local JWT | ADR-041 |
| CY-ADR-09 | Durable revocation | ADR-041 |
| CY-ADR-10 | Service authorization | ADR-042 |
| CY-ADR-11 | Unique instance identity | ADR-042 |
| CY-ADR-12 | Targeted revoke and terminate | ADR-042 |
| CY-ADR-13 | Workforce permissions | ADR-040 |
| CY-ADR-14 | Distributed prevention | ADR-042 |
| CY-ADR-15 | Reuse telemetry | ADR-030 |
| CY-ADR-16 | Structured events | ADR-030 |
| CY-ADR-17 | Durable audit | ADR-044 |
| CY-ADR-18 | Direct and correlated detection | ADR-032 |
| CY-ADR-19 | Versioned rules | ADR-032 |
| CY-ADR-20 | Incident grouping | ADR-032 |
| CY-ADR-21 | Independent alert delivery | ADR-032 |
| CY-ADR-22 | Unknown monitoring | ADR-032 |
| CY-ADR-23 | CI events | ADR-032 |
| CY-ADR-24 | Targeted containment | ADR-038 |
| CY-ADR-25 | Inbound and outbound isolation | ADR-023 |
| CY-ADR-26 | Revoke and terminate connections | ADR-042 |
| CY-ADR-27 | Human authorization | ADR-038 |
| CY-ADR-28 | Preserve financial state | ADR-044 |
| CY-ADR-29 | Independent containment verification | ADR-044 |
| CY-ADR-30 | Emergency CI suspension | ADR-053 |
| CY-ADR-31 | Allowlisted OCS | ADR-038 |
| CY-ADR-32 | Security readiness | ADR-029 |
| CY-ADR-33 | Failed or unknown blocks | ADR-029 |
| CY-ADR-34 | InfoSec authorization | ADR-029 |
| CY-ADR-35 | Four assurance dimensions | ADR-029 |
| CY-ADR-36 | Separate authorization and clearance | ADR-029 |
| CY-ADR-37 | Cyber timing | ADR-029 |
| CY-ADR-38 | Shared dependency assessment | ADR-029 |
| CY-ADR-39 | Protected restoration | ADR-052 |
| CY-ADR-40 | Zero loss and integrity | ADR-029 |
| CY-ADR-41 | Six modules | ADR-035 |
| CY-ADR-42 | Persistent posture | ADR-035 |
| CY-ADR-43 | Independent statuses | ADR-035 |
| CY-ADR-44 | Restricted drilldown | ADR-035 |
| CY-ADR-45 | REST/SSE reuse | ADR-035 |
| CY-ADR-46 | Existing persistence | ADR-035 |
| CY-ADR-47 | Independent execution and audit | ADR-038 |
| CY-ADR-48 | Business impact | ADR-035 |
| CY-ADR-49 | Integrated assessments | ADR-045 |
| CY-ADR-50 | Immutable artifact | ADR-045 |
| CY-ADR-51 | SBOM | ADR-045 |
| CY-ADR-52 | Digest signature provenance | ADR-045 |
| CY-ADR-53 | Separate permissions | ADR-045 |
| CY-ADR-54 | Short-lived credentials | ADR-045 |
| CY-ADR-55 | Independent eligibility | ADR-045 |
| CY-ADR-56 | Protected workflows | ADR-045 |
| CY-ADR-57 | Emergency suspension | ADR-053 |
| CY-ADR-58 | CI events | ADR-045 |
| CY-ADR-59 | Inventory trace | ADR-045 |
| CY-ADR-60 | CYB-11 | ADR-028 |
| CY-ADR-61 | Continuous assurance | ADR-054 |
| CY-ADR-62 | Inventory | ADR-054 |
| CY-ADR-63 | Periodic and event assessments | ADR-054 |
| CY-ADR-64 | Versioned policies | ADR-054 |
| CY-ADR-65 | Formal change | ADR-054 |
| CY-ADR-66 | Independent validation | ADR-054 |
| CY-ADR-67 | Lifecycle trace | ADR-054 |
| CY-ADR-68 | G6 transfer | ADR-054 |
| CY-ADR-69 | Reuse | ADR-049 |
| CY-ADR-70 | On-demand scans | ADR-049 |
| CY-ADR-71 | No extra permanent containers | ADR-049 |
| CY-ADR-72 | Retain targets | ADR-050 |
| CY-ADR-73 | Storage | ADR-050 |
| CY-ADR-74 | Five validations | ADR-051 |
| CY-ADR-75 | Rebaseline | ADR-051 |
| CY-ADR-76 | Single host limitation | ADR-050 |

Proposed new ADR-052: protected restoration; ADR-053: emergency release suspension; ADR-054: continuous security assurance.


#### 2.12.2 Requirements traceability

##### Business outcome alignment

| Business outcome | Architecture response | Reference |
|---|---|---|
| BO-01 Business continuity | Traffic management, failure containment and regional recovery | 2.5–2.6 |
| BO-02 Proactive detection and impact reduction | Telemetry, alerting and automated containment | 2.6–2.8 |
| BO-03 Financial integrity and reconciliation | Ledger, idempotency, durable messaging and reconciliation | 2.2–2.4 |
| BO-04 Correlated observability | Metrics, logs, traces and persistent transaction correlation | 2.7–2.8 |
| BO-05 Recovery assurance | Independent technical and business validation | 2.6–2.8 |
| BO-06 Evidence-based validation | Controlled experiments, testing and retained evidence | 2.8–2.11 |

##### Functional requirements alignment

| Requirement family | Architecture coverage | Reference |
|---|---|---|
| FR-C01–08 | Customer banking journeys, authentication and payment status | 2.2–2.4, 2.9 |
| FR-R01–07 | Compliance, fraud and cross-product risk controls | 2.2–2.4 |
| FR-CC01–09 | Shared Command Centre controls and operational alerts | 2.7–2.8 |
| FR-E01–16 | Executive business visibility and recovery exposure | 2.6–2.8 |
| FR-T01–10 | Logical and runtime service topology | 2.5, 2.7–2.8 |
| FR-O01–14 | Metrics, logs, traces and correlated investigation | 2.7–2.8 |
| FR-TM01–14 | Actual workload generation and traffic management | 2.5, 2.8, 2.11 |
| FR-RE01–16 | Controlled resilience experiments and evidence | 2.6, 2.8 |
| FR-RA01–18 | Recovery, reconciliation and operational assurance | 2.4, 2.6–2.9 |

##### Non-functional requirements alignment

| Requirement family | Architecture coverage | Reference |
|---|---|---|
| Performance | Capacity, admission, workload and latency validation | 2.3, 2.5, 2.7, 2.11 |
| NFR-AV01–25 | Availability, SLOs, error budgets and change classification | 2.5–2.7, 2.10 |
| NFR-RC01–10 | Technical and business RTO, protected-data RPO | 2.4–2.6 |
| NFR-DI01–12 | Financial integrity and transaction consistency | 2.2–2.4, 2.6 |
| NFR-SC01–10 | Horizontal scaling and controlled capacity management | 2.5, 2.8, 2.11 |
| NFR-SE01–18 | Authentication, authorization, network and data protection | 2.5, 2.9 |
| NFR-OB01–21 | Correlated telemetry, alerting and visibility resilience | 2.7–2.8 |
| NFR-MA01–15 | Maintainability, versioning, deployment and rollback | 2.1, 2.10–2.11 |

##### Business integrity alignment

| Integrity control | Architecture response | Reference |
|---|---|---|
| BI-01 | Persistent idempotency and unique financial operation identity | 2.3–2.4 |
| BI-02 | Atomic funds reservation and available-balance validation | 2.4 |
| BI-03 | Mandatory screening and applicable enhanced risk assessment | 2.2–2.3 |
| BI-04 | Completion only after required settlement and accounting evidence | 2.3 |
| BI-05 | Explicit uncertain-outcome verification | 2.3–2.4 |
| BI-06 | Release or compensate confirmed unsuccessful operations | 2.3–2.4 |
| BI-07 | Recovery consistency and reconciliation | 2.4, 2.6 |
| BI-08 | Durable and protected audit evidence | 2.4, 2.9 |

BI-06 and associated financial lifecycle requirements
were aligned through Planning Action PA-001; verify the published baseline.

The above tables establish requirement-family
architecture coverage.

They do not represent completed individual
requirement-to-test traceability.

Individual requirement identifiers, architecture
references, test cases and acceptance evidence
must be reconciled against the authoritative
PLN-002 requirements baseline.

The Integrated Test Strategy, PLN-004, establishes
the detailed requirement-to-test traceability matrix.

##### Resilience scenario traceability

| Scenario | Architecture controls | Validation focus |
|---|---|---|
| RS-01 Downstream unavailable | Circuit breaker, bounded retry and durable pending state | Dependency isolation and recovery |
| RS-02 Latency and timeout | Timeout budgets, backoff, jitter and retry ownership | Latency containment and retry amplification |
| RS-03 Traffic surge | Rate limiting, backpressure, load shedding and scaling | Capacity protection |
| RS-04 Application crash | Health checks, routing isolation and restart | Instance recovery |
| RS-05 Database failure | Write safety, replication, fencing and promotion | Durability and financial consistency |
| RS-06 Messaging backlog | Consumer scaling, bounded queues and backpressure | Durable processing and backlog recovery |
| RS-07 Regional outage | Readiness-gated regional failover | Regional continuity and safe promotion |
| RS-08 Partial transaction | Idempotency, outcome verification and reconciliation | Financial integrity and recovery |

All eight operational scenarios remain mandatory, alongside eleven cybersecurity scenarios.

Each scenario requires baseline, disruption,
containment, recovery and assurance evidence.

##### CY-22 — Integrated validation coverage

![CY-22 — Integrated validation coverage](assets/architecture/cybersecurity/CY-22.svg)

CYB-01 credential abuse; 02 customer session; 03 application compromise; 04 service credentials; 05 untrusted artifact; 06 unauthorized config; 07 payment API abuse; 08 privileged recovery abuse; 09 monitoring disruption; 10 destructive data; 11 CI/CD identity compromise. Excludes invalid runs and retests. Mandatory traceability, audit, artifact verification and SBOM 100%; zero unauthorized access/postings/actions, acknowledged loss and unresolved critical vulnerabilities.

19 mandatory scenarios: 8 operational and 11 cybersecurity; 3 valid executions each, 57 total excluding invalid runs and retests. Individual requirement mapping belongs in GOV-001.

#### 2.12.3 Architecture risks, assumptions and dependencies

##### Architecture risk register

| Risk ID | Risk | Rating | Mitigation | Status |
|---|---|---|---|---|
| AR-001 | Shared-host memory capacity may be insufficient | High | Incremental resource benchmarking and tuning | Open |
| AR-002 | Zero-RPO durability may not be achievable with the provisional replication design | High | Validate persistence, acknowledgement and failover policies | Open |
| AR-003 | Architecture complexity may exceed available delivery effort | High | Dependency-driven delivery sequencing and early integration | Open |
| AR-004 | Full payment tracing may exceed stress-workload capacity | Medium-High | Measure instrumentation, ingestion and storage overhead | Open |
| AR-005 | ARM64 compatibility may constrain selected images | Medium | Validate pinned images before integration | Open |
| AR-006 | Database failover may exceed approved recovery targets | TBD | Validate fencing, promotion and readiness | Open |
| AR-007 | Durable messaging may lose acknowledged work during failure | TBD | Validate persistence and recovery guarantees | Open |
| AR-008 | Restricted fault injection may require additional runtime permissions | TBD | Implement allowlisted adapters and independent safety controls | Open |
| AR-009 | Telemetry failure may obscure recovery evidence | TBD | Independent watchdog and stale-state controls | Open |
| AR-010 | Rolling deployment may exceed available temporary capacity | TBD | Validate replacement and drain capacity | Open |
| AR-011 | Certificate and secret rotation may interrupt service connectivity | TBD | Controlled rotation and readiness validation | Open |
| AR-012 | Schema migration may compromise financial consistency | TBD | Compatible migrations and reconciliation | Open |
| AR-013 | Operational and audit persistence may exceed provisional resource allocation | TBD | Establish storage ownership, durability and sizing | Open |
| AR-014 | External outcome uncertainty may prolong business recovery | TBD | Outcome inquiry, reconciliation and controlled intervention | Open |

The first five ratings reflect the approved
architecture feasibility assessment.

Additional risks consolidate outstanding design
and validation concerns. Their formal ratings,
ownership and treatment dates require integrated
program planning.

##### Architecture assumptions

| ID | Assumption |
|---|---|
| AA-001 | The local Apple Silicon host remains available for implementation |
| AA-002 | Docker resources can be configured within the approved host envelope |
| AA-003 | Required container images support ARM64 or an acceptable compatible runtime |
| AA-004 | All customer, payment and external network data are synthetic |
| AA-005 | Logical regional simulation is sufficient for the approved learning objectives |
| AA-006 | External payment networks are controlled persistent simulators |
| AA-007 | Logical environments may operate sequentially |
| AA-008 | Applicable free-use software editions remain available |
| AA-009 | Approved business and security controls remain mandatory during optimization |
| AA-010 | Operational decisions use deterministic policies and authorized human actions |

##### Architecture dependencies

| Dependency | Required capability |
|---|---|
| Identity | Trusted authentication and scoped service identity |
| Financial persistence | Atomic posting, reservation and authoritative transaction evidence |
| Durable messaging | Safe acknowledgement, delivery and recovery |
| External network simulation | Persistent instruction identity and outcome verification |
| Regional infrastructure | Routing, replication, fencing and readiness |
| Observability | Correlated telemetry and reliable freshness assessment |
| Operational Control | Authorized and durable recovery coordination |
| Testing infrastructure | Controlled workload and failure injection |
| Engineering delivery | Versioned artifacts, configuration and migration compatibility |
| Host capacity | Sufficient measured CPU, memory and storage |

##### Architectural limitations

- The two simulated regions share one physical host.
- Physical-host disaster recovery is not demonstrated.
- External payment networks are simulated.
- Enterprise regulatory compliance is not certified.
- Physical enterprise firewalls and carrier-grade DDoS protection are not reproduced.
- Annual availability objectives cannot be proven through a short simulation.
- Provisional resource estimates are not measured capacity.
- Architecture approval does not establish production readiness.

#### 2.12.4 Outstanding architecture actions and validation

##### Planning actions — current status

| Action ID | Required action | Proposed owner | Required checkpoint |
|---|---|---|---|
| PA-001 | Financial lifecycle alignment completed per Program Owner; verify published baseline | Program Owner | Completed; verification pending |
| PA-002 | Complete consolidated PLN-003 technical review; visual review passed December 9, 2026 | Program Owner | Before G2 |
| PA-003 | Reconcile architecture coverage against individual PLN-002 requirements | Program Owner | Before G2 |
| PA-004 | Resolve GOV-001 governance exception EXC-001 | Program Owner | Before G2 |
| PA-005 | Incorporate architecture dependencies and feasibility risks into PLN-001 | Program Owner | Before G2 |
| PA-006 | Incorporate architecture validation into PLN-004 | Program Owner | Before G2 |

PA-001 is the previously established requirements
alignment action.

PA-002 through PA-006 are consolidated planning
action references proposed for tracking and
require confirmation in the integrated plan.

##### PA-001 historical requirements alignment scope

The requirements baseline must be reconciled with
the approved architecture for:

- Financial reservation and debit sequence.
- Financial commitment before external submission.
- Product-specific clearing and settlement.
- Independent Bank ACK and Network ACK.
- Customer-visible pending payment states.
- Confirmed unsuccessful payment compensation.
- Unknown external outcome verification.
- Accounting recovery without duplicate submission.
- Reconciliation and financial-integrity acceptance.
- Regional readiness and failover refinements.
- Removal of temporary testing infrastructure before Warranty.

Requirements changes must preserve traceability
and receive explicit approval.

PLN-002 is not modified by this architecture
documentation script.

##### Outstanding engineering validation

| Reference | Validation area | Required evidence |
|---|---|---|
| EV-001 | Resource feasibility | Measured incremental runtime consumption |
| EV-002 | Database durability | Acknowledged-write recovery and safe promotion |
| EV-003 | Messaging durability | Acknowledged-message recovery and deduplication |
| EV-004 | Financial integrity | Transaction conservation and reconciliation |
| EV-005 | Performance | Approved sustained, peak and stress workloads |
| EV-006 | Regional resilience | Readiness, fencing, failover and failback |
| EV-007 | Observability | Coverage, latency, freshness and failure isolation |
| EV-008 | Security | Identity, authorization, encryption and audit |
| EV-009 | Operational controls | Authorized, idempotent and durable actions |
| EV-010 | Experiment safety | Allowlisted injection and verified termination |
| EV-011 | Deployment | Rolling replacement and compatible rollback |
| EV-012 | Configuration | Version validation, drift and controlled recovery |
| EV-013 | Schema evolution | Concurrent-write-safe compatible migration |
| EV-014 | Warranty transition | Testing runtime removal and permanent capability validation |
| EV-015 | Recovery assurance | Independent technical and business RTO/RPO evidence |

These validation groups consolidate the detailed
validation registers contained in Sections 2.1–2.11.

The detailed section-level validation references
remain applicable.

PLN-004 must establish individual test cases,
expected results, measurement boundaries and
acceptance criteria.

##### Outstanding implementation design details

| Area | Detail requiring resolution |
|---|---|
| Screening | Thresholds, velocity windows and risk freshness |
| FX | Quote expiry, refresh policy and fee treatment |
| Settlement | Synthetic calendars, cutoffs and processing windows |
| Financial accounting | Fee recognition, refund and FX posting details |
| Database replication | Exact durability, fencing and promotion mechanisms |
| Messaging | Persistence, acknowledgement, replication and recovery |
| Operational persistence | Storage ownership, capacity and protected-data RPO |
| SLO persistence | Storage ownership and measurement policy |
| Retry policies | Operation-specific budgets, deadlines and backoff |
| Scaling | Minimum, maximum, cooldown and capacity thresholds |
| Security | Key rotation, revocation and certificate lifecycle |
| Telemetry | Scrape intervals, alert rules and independent watchdog |
| Configuration | Hot reload versus controlled restart |
| Deployment | Batch sizing, drain timing and rollback boundaries |
| Capacity | Measured component resource allocations |
| Technology | Pinned versions, image digests and license verification |

These details must be resolved at the applicable
planning or implementation checkpoint.

Any unresolved item affecting the validity of
the G2 baseline must be explicitly assessed
before engineering execution is authorized.

##### Additional engineering validations
| ID | Required evidence |
|---|---|
| EV-016 | Security telemetry overhead, detection latency and runtime consumption |
| EV-017 | Targeted identity revocation, connection termination and isolation |
| EV-018 | CI/CD trust separation, independent verification and suspension |
| EV-019 | Protected backup restoration and acknowledged transaction reconstruction |
| EV-020 | Independent security monitoring and cyber recovery readiness |

#### 2.12.5 Architecture approval and publication

##### Architecture review checklist

| Review area | Current status |
|---|---|
| Architecture decisions 2.1–2.11 | Approved |
| Architecture document generation | Complete |
| Requirements-family coverage | Documented |
| Individual requirements reconciliation | Pending |
| Technical consistency review | Pending |
| Diagram structural validation | Complete |
| Desktop diagram readability | Passed |
| Mobile diagram readability | Passed |
| Light and dark theme readability | Not separately confirmed |
| Diagram-to-text consistency | Pending |
| Architecture risk consolidation | Documented |
| Outstanding action confirmation | Tracked |
| Program Owner document approval | Approved v1.0, December 13, 2026 |
| GitHub publication | Complete |

##### Historical v0.2 conditional approval record

| Approval field | Record |
|---|---|
| Document | PLN-003 Architecture & Design |
| Version | 0.2 |
| Approval date | December 9, 2026 |
| Approving authority | Program Owner |
| Architecture decisions | Sections 2.1–2.11 approved |
| Approval decision | Conditional Approval |
| Publication status | Published |
| Final approval checkpoint | G2 Planning Baseline Review |
| G2 authorization | Pending |

The Program Owner conditionally approves PLN-003 as the
technical baseline for continued program planning,
acknowledging the documented architecture decisions,
residual risks, assumptions and limitations.

Desktop and mobile rendering validation was successfully
completed and confirmed by the Program Owner on
December 9, 2026.

##### Conditions for final approval — historical v0.2 record

| ID | Approval condition | Status |
|---|---|---|
| CON-01 | Complete consolidated technical consistency validation across architecture decisions, diagrams and documented design. | Open |
| CON-02 | Complete PA-001 and align PLN-002 with the approved architecture. | Open |
| CON-03 | Establish individual requirements, architecture and test traceability. | Open |
| CON-04 | Incorporate all 14 architecture risks into PLN-001 with ratings, ownership, mitigation plans and target dates. | Open |
| CON-05 | Establish and assess the integrated delivery, resource, schedule and financial baseline. | Open |
| CON-06 | Incorporate outstanding engineering validation activities into PLN-001 and PLN-004 with measurable acceptance criteria. | Open |

Historical conditions are tracked through the current GOV-001 G2 acceptance conditions.

##### Historical v0.4 approval conditions

| ID | Condition | Status |
|---|---|---|
| CON-01 | Technical and diagram consistency | Open |
| CON-02 | PA-001 financial alignment | Completed per owner; publication verification pending |
| CON-03 | Individual traceability | Open |
| CON-04 | Integrated architecture and cyber risks | Open |
| CON-05 | Delivery and financial rebaseline | Open |
| CON-06 | EV-001–020 validation planning | Open |
| CON-07 | PLN-002 CYB-11 alignment | Open |
| CON-08 | Visual and reference consistency | Open |

##### Approval boundaries

- Conditional approval authorizes continued program planning.
- Conditional approval does not authorize engineering execution.
- Architecture approval does not establish demonstrated technical feasibility or production readiness.
- Engineering validation will occur during the applicable delivery phases.
- Financial integrity, security and mandatory resilience requirements cannot be relaxed without formal change approval.
- All residual architecture risks remain subject to active program governance.

##### Planning gate relationship

PLN-003 is one of four mandatory Planning artifacts.

| Artifact | Purpose |
|---|---|
| PLN-001 Integrated Program Plan | Delivery baseline, workstreams, schedule, financials and governance |
| PLN-002 Requirements Specification | Authoritative business, functional and non-functional requirements |
| PLN-003 Architecture & Design | Technical design and architecture decisions |
| PLN-004 Integrated Test Strategy | Verification, validation and acceptance approach |

Engineering execution remains subject to G2 Planning
Baseline Review authorization.




##### Current v0.4 review disposition

Historical v0.2 approval above is not current publication evidence. CON-01 consistency, CON-03 individual trace, CON-04 risks, CON-05 delivery baseline and CON-06 validation planning remain open. CON-02 PA-001 completed per owner; verify publication. CON-07 CYB-11 requirements alignment and CON-08 visual/reference consistency remain open. G2 not authorized.


##### SSC-19 feasibility disposition — December 13, 2026

Program Owner accepted standard GitHub-hosted runners for the simulation. Runner-wide egress enforcement is not established. Use pinned dependencies/actions, network-disabled build/test steps where feasible, separate publishing permissions, independent artifact verification and no production credentials in build jobs. No self-hosted runner or additional cloud infrastructure. Validate isolation and release controls in WBS-025.05 and EV-018; AR-017 remains at current score 20 until evidence supports reassessment.

### Baseline V2 architecture implementation alignment — 2026-12-28

The architecture remains aligned to the approved V2 release sequence: GMT and foundational resilience in R1, Wire and distributed resilience in R2, and enterprise/cyber resilience in R3. Existing service ownership, identity boundaries, financial posting lifecycle, unknown-outcome handling, cumulative regression and mandatory security controls remain unchanged. V2 WBS activation changes delivery sequencing and traceability coverage; it does not authorize a design waiver or treat component completion as formal architecture or requirement acceptance.

Release-specific G3 evidence must demonstrate the applicable architecture, security, recovery, financial reconciliation, production validation and cleanup controls before authorization. Unvalidated capacity remains an explicit architecture delivery risk, not an assumed platform capability.

## Baseline V2 — Release architecture addenda

The consolidated target architecture remains authoritative.
These addenda describe cumulative release deployment scope.
They do not authorize changes to service ownership, identity
boundaries, financial posting, trust boundaries or security
controls. All architecture decisions remain applicable.

Historical standalone Warranty provisions are superseded
by the release production-exit lifecycle.

### Addendum R1 — GMT + Foundational Resilience

**Baseline production target:** 2027-02-26

![Release deployment scope](assets/architecture/releases/R1-deployment-scope.svg)

| Deployment classification | Capability |
|---|---|
| New / enhanced | GMT banking and payment processing |
| New / enhanced | Identity, gateway and foundational security |
| New / enhanced | Service-owned persistence and financial integrity |
| New / enhanced | Core telemetry, alerting and recovery controls |
| Existing / regression | None |
| Future / disabled | Wire payment processing |
| Future / disabled | Distributed resilience extensions |
| Future / disabled | Enterprise and advanced cyber resilience |

**Dependencies:** Foundation acceptance remains on HOLD. Applicable independent engineering may proceed only under existing conditional authorization.

**Acceptance:** Four operational and six cybersecurity scenarios; GMT posting, reconciliation and recovery evidence.

Retain applicable service-owned databases, trust
boundaries, identity, financial controls and permanent
operational capabilities. Remove temporary testing
runtime and permissions following production validation.
Retain evidence and perform post-cleanup regression.

[Requirements](PLN-002-requirements-specification.md) · [Integrated test strategy](PLN-004-integrated-test-strategy.md)

### Addendum R2 — Wire + Distributed Resilience

**Baseline production target:** 2027-03-31

![Release deployment scope](assets/architecture/releases/R2-deployment-scope.svg)

| Deployment classification | Capability |
|---|---|
| New / enhanced | Wire banking and payment processing |
| New / enhanced | Cross-product compliance and fraud applicability |
| New / enhanced | Distributed failover and messaging resilience |
| New / enhanced | Enhanced correlation, capacity and recovery controls |
| Existing / regression | Accepted GMT capabilities |
| Existing / regression | Foundational identity and security |
| Existing / regression | Financial integrity and core observability |
| Future / disabled | Enterprise regional resilience extensions |
| Future / disabled | Advanced cyber recovery assurance |

**Dependencies:** Applicable R1 production exit and cumulative regression evidence remain mandatory.

**Acceptance:** Seven operational and nine cybersecurity scenarios; cross-product reconciliation and distributed recovery.

Retain applicable service-owned databases, trust
boundaries, identity, financial controls and permanent
operational capabilities. Remove temporary testing
runtime and permissions following production validation.
Retain evidence and perform post-cleanup regression.

[Requirements](PLN-002-requirements-specification.md) · [Integrated test strategy](PLN-004-integrated-test-strategy.md)

### Addendum R3 — Enterprise + Cyber Resilience

**Baseline production target:** 2027-04-29

![Release deployment scope](assets/architecture/releases/R3-deployment-scope.svg)

| Deployment classification | Capability |
|---|---|
| New / enhanced | Enterprise and regional resilience |
| New / enhanced | Advanced cybersecurity recovery assurance |
| New / enhanced | Enterprise-wide operational correlation |
| New / enhanced | Consolidated independent recovery validation |
| Existing / regression | GMT and Wire capabilities |
| Existing / regression | Foundational and distributed resilience |
| Existing / regression | Existing financial and security controls |
| Future / disabled | None |

**Dependencies:** Applicable R1 and R2 production exits, cumulative regression and mandatory security clearance.

**Acceptance:** All eight operational and eleven cybersecurity scenarios, with independent recovery assurance.

Retain applicable service-owned databases, trust
boundaries, identity, financial controls and permanent
operational capabilities. Remove temporary testing
runtime and permissions following production validation.
Retain evidence and perform post-cleanup regression.

[Requirements](PLN-002-requirements-specification.md) · [Integrated test strategy](PLN-004-integrated-test-strategy.md)
