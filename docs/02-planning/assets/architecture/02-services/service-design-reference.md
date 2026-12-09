# Service Architecture Reference

**Parent artifact:** PLN-003 Architecture & Design

**Architecture section:** 2.2

This supporting reference preserves the detailed architecture content and shares the approval lifecycle of PLN-003.

[Return to PLN-003](../../../PLN-003-architecture-and-design.md)

---

### 2.2 Service Architecture

#### 2.2.1 Logical architecture

![SVC-01 — Application, domain and infrastructure layers](../02-services/SVC-01-logical-layers.svg)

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

![SVC-02 — Product and ingress services](../02-services/SVC-02-product-services.svg)

![SVC-03 — Shared domain services](../02-services/SVC-03-shared-domain-services.svg)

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

All eleven services have independent deployment boundaries. Replica counts
and resource allocations are defined in Sections 2.5 and 2.11.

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

GMT and Wire maintain independent transaction records, settlement
references, recovery workflows and reconciliation outcomes.

Both products use the same authoritative ledger to prevent concurrent
spending of the same customer funds. Product-specific clearing and
settlement accounting remain distinguishable within that ledger.

Services do not directly access another service's database.

#### 2.2.4 Compliance and fraud screening

![SVC-04 — Compliance-first screening flow](../02-services/SVC-04-compliance-fraud-screening.svg)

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

Funds reservation follows successful applicable screening. Detailed
payment and accounting sequences are defined in Sections 2.3 and 2.4.

#### 2.2.5 Consolidated customer risk

![SVC-05 — Cross-product risk assessment](../02-services/SVC-05-cross-product-risk.svg)

The Fraud and Risk service maintains a consolidated customer risk profile
across GMT and Wire.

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

![SVC-06 — FX quote and confirmation sequence](../02-services/SVC-06-fx-quote-sequence.svg)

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

![SVC-07 — FX dependency resilience](../02-services/SVC-07-fx-resilience.svg)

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

![SVC-08 — Reconciliation and recovery ownership](../02-services/SVC-08-reconciliation.svg)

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

![SVC-09 — Wire settlement-window behaviour](../02-services/SVC-09-wire-settlement-window.svg)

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

---
