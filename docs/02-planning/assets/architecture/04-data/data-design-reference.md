# Data Architecture Reference

**Parent artifact:** PLN-003 Architecture & Design

**Architecture section:** 2.4

This supporting reference preserves the detailed architecture content and shares the approval lifecycle of PLN-003.

[Return to PLN-003](../../../PLN-003-architecture-and-design.md)

---

### 2.4 Data Architecture & Financial Integrity

#### 2.4.1 Database ownership and persistence boundaries

![DATA-01 — Service-owned database architecture](../04-data/DATA-01-service-data-ownership.svg)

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

Redis supports rate limiting and eligible risk acceleration.
It does not replace authoritative financial or screening records.

Operational control, availability and change-history persistence
require additional allocation during implementation planning.

##### Account and Ledger logical data model

![DATA-02 — Account and Ledger ERD](../04-data/DATA-02-ledger-erd.svg)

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

![DATA-03A — Payment records and references](../04-data/DATA-03A-payment-records-erd.svg)

![DATA-03B — Payment processing and durable messaging](../04-data/DATA-03B-payment-processing-erd.svg)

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

![DATA-04 — Shared ledger and product-specific clearing](../04-data/DATA-04-clearing-account-structure.svg)

The Account and Ledger Service maintains one authoritative customer
balance across GMT and Wire.

Each product has separate clearing and settlement accounting
structures within the shared ledger.

This supports product-specific reconciliation without creating
independent customer balance authorities.

##### Financial posting lifecycle

![DATA-05 — Financial commitment and settlement accounting](../04-data/DATA-05-financial-posting-lifecycle.svg)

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

![DATA-06 — Illustrative currency-specific accounting](../04-data/DATA-06-fx-accounting.svg)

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

![DATA-07 — Cross-product concurrent funds reservation](../04-data/DATA-07-concurrent-funds-reservation.svg)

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

![DATA-08 — Ledger transactional outbox](../04-data/DATA-08-ledger-outbox.svg)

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

![DATA-09 — Idempotent consumer processing](../04-data/DATA-09-consumer-idempotency.svg)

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

![DATA-10 — Customer payment idempotency](../04-data/DATA-10-payment-idempotency.svg)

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

##### Critical-data replication

![DATA-11 — Critical database replication model](../04-data/DATA-11-critical-data-replication.svg)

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

![DATA-12 — Database failover and write safety](../04-data/DATA-12-database-failover.svg)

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

#### 2.4.7 Financial reconciliation and discrepancy recovery

![DATA-13 — Reconciliation data flow](../04-data/DATA-13-reconciliation-data-flow.svg)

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

![DATA-14 — Data retention and evidence protection](../04-data/DATA-14-retention-lifecycle.svg)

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

PA-001 remains open for alignment of the requirements baseline
with the approved financial lifecycle.

---
