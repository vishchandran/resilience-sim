# Payment Processing Reference

**Parent artifact:** PLN-003 Architecture & Design

**Architecture section:** 2.3

This supporting reference preserves the detailed architecture content and shares the approval lifecycle of PLN-003.

[Return to PLN-003](../../../PLN-003-architecture-and-design.md)

---

### 2.3 Payment Flows & Transaction Lifecycle

#### 2.3.1 Customer authentication and banking access

![PAY-01 — Customer authentication and authorized banking access](../03-payments/PAY-01-customer-authentication.svg)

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

![PAY-02A — Request, funds and FX validation](../03-payments/PAY-02A-gmt-request-validation.svg)

![PAY-02B — Mandatory compliance and fraud screening](../03-payments/PAY-02B-gmt-screening.svg)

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

![PAY-03 — GMT normal financial execution](../03-payments/PAY-03-gmt-financial-execution.svg)

GMT normally follows a synchronous processing path.

1. Reserve the principal and applicable fees.
2. Atomically debit the customer, credit the relevant clearing account,
   consume the reservation and persist the financial posting and outbox.
3. Persist the product submission intent.
4. Submit the instruction using a stable external reference.
5. Obtain the authoritative external outcome.
6. Complete internal settlement accounting.
7. Persist the completed payment state.
8. Return the completed outcome to the customer.

External submission cannot proceed until the internal debit is confirmed.

If the Ledger response is lost, verify the existing operation before
retrying or submitting externally.

#### 2.3.4 GMT — Degraded and asynchronous processing

![PAY-04A — Confirmed downstream unavailability](../03-payments/PAY-04A-gmt-deferred-processing.svg)

![PAY-04B — Unknown external payment outcome](../03-payments/PAY-04B-gmt-unknown-outcome.svg)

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

![PAY-05 — Wire internal acceptance and Bank ACK](../03-payments/PAY-05-wire-acceptance.svg)

Wire uses an asynchronous external submission model.

Required validation, FX confirmation, screening, funds reservation
and financial commitment occur before Bank ACK.

The product service durably records the accepted payment and submission
instruction using its transactional outbox.

The customer acknowledgement and outbox publication may proceed
independently after durable internal acceptance.

The Bank ACK does not depend on receipt of a Network ACK.

#### 2.3.6 International Wire — Network processing and settlement

![PAY-06 — Wire network submission and settlement](../03-payments/PAY-06-wire-network-settlement.svg)

| Processing stage | Meaning |
|---|---|
| Accepted, awaiting submission | Bank has durably accepted the payment |
| Submitted | External network has acknowledged the instruction |
| Pending settlement window | Waiting for an eligible scheduled window |
| Pending settlement | Instruction accepted; final outcome outstanding |
| Under verification | Authoritative outcome is uncertain |
| Completed | External settlement and internal accounting confirmed |
| Failed | Definitive unsuccessful outcome and required funds resolution confirmed |

The Wire Network Simulator supports configurable settlement windows,
instruction persistence, idempotency and authoritative outcome inquiry.

Scheduled settlement waiting is distinguishable from technical
processing delays and unavailable dependencies.

#### 2.3.7 Bank ACK, Network ACK and settlement confirmation

![PAY-07 — Acknowledgement boundaries](../03-payments/PAY-07-acknowledgement-boundaries.svg)

| Event | Sender | Receiver | Meaning |
|---|---|---|---|
| Bank ACK | Bank | Customer | Payment durably accepted for processing |
| Network ACK | External network | Bank | Instruction received and accepted by the network |
| Settlement confirmation | External network | Bank | Authoritative external settlement outcome |
| Completion confirmation | Bank | Customer | External success and internal accounting confirmed |

These events are not interchangeable.

A Network ACK does not establish settlement. A Bank ACK does not
establish external submission or completion.

For normal synchronous GMT, the customer may receive the completed
outcome directly rather than an intermediate Bank ACK.

#### 2.3.8 Financial commitment and compensation

![PAY-08 — Financial posting and outcome resolution](../03-payments/PAY-08-financial-posting-flow.svg)

| Financial stage | Customer funds | Internal accounting |
|---|---|---|
| Reservation | Available balance reduced | Reservation recorded |
| Debit commitment | Customer debit posted | Product clearing credited; reservation consumed |
| External submission | Debit remains posted | No duplicate customer debit |
| Network ACK | No additional debit | No additional settlement posting |
| Confirmed settlement | Debit remains posted | Settlement accounting completed |
| Confirmed rejection | Compensating credit as applicable | Clearing obligation reversed |
| Unknown outcome | Debit retained | Verification and reconciliation pending |

Financial postings are durable and auditable.

Compensation creates a new linked accounting entry rather than
deleting or modifying the original financial posting.

An uncommitted reservation may be released after confirmed failure.
A committed debit requires the appropriate compensating entry.

Fee refund and recognition rules remain subject to product-specific
policy. Detailed ledger and currency accounting appear in Section 2.4.

#### 2.3.9 Common transaction lifecycle

![PAY-09 — Common transaction state model](../03-payments/PAY-09-transaction-lifecycle.svg)

GMT and Wire maintain independent transaction records using common
lifecycle rules.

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

Pending is qualified by a reason rather than represented as a generic
failure.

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

![PAY-10 — Screening failure and review paths](../03-payments/PAY-10-screening-failure.svg)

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

![PAY-11 — External outcome verification and recovery](../03-payments/PAY-11-unknown-external-outcome.svg)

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

![PAY-12 — Internal accounting recovery](../03-payments/PAY-12-accounting-recovery.svg)

External settlement success and internal accounting success are
separate conditions.

If the external network confirms settlement but internal accounting
fails or remains uncertain, the payment remains pending recovery.

The owning service verifies the existing ledger operation and
completes the missing accounting idempotently.

The payment is not resubmitted externally and the customer is not
refunded merely because internal accounting failed.

#### 2.3.13 Retry ownership and retry budgets

![PAY-13 — Retry ownership and recovery transition](../03-payments/PAY-13-retry-ownership.svg)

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

![PAY-14 — Product-specific durable messaging](../03-payments/PAY-14-durable-messaging.svg)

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

![PAY-15 — Authorized recovery and replay](../03-payments/PAY-15-controlled-replay.svg)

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

#### 2.3.18 Requirements alignment and open action

**PA-001 — Financial lifecycle requirements alignment**

The approved architecture refines the funds-management lifecycle
to reservation, durable customer debit, product clearing, external
submission and settlement accounting.

Confirmed unsuccessful committed payments require compensating
entries rather than simple reservation release.

The requirements baseline must be updated to reflect this approved
financial lifecycle, acknowledgement semantics, compensation,
reconciliation and associated acceptance criteria before G2.

PLN-002 remains unchanged by this document-generation activity.

---
