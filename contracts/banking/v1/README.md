# Banking API contracts — v1

Status: Draft — WBS-007.01

## Ownership

- CIAM owns authentication and session management.
- API Gateway owns ingress authentication and routing.
- Account Ledger owns account discovery, balances and posting history.
- GMT and Wire own their respective payment lifecycles.
- Customer frontend consumes APIs and does not access databases.

## Security

Customer identity must originate from verified authentication.
Never trust customer identifiers supplied by the browser.

The proposed synthetic identity mapping associates the verified
CIAM subject UUID with the ledger customer_id UUID.

Every account and posting query must enforce customer ownership.
Missing and non-owned resources must be indistinguishable.

Service-to-service communication requires authenticated transport
and independently enforced service authorization.

Access tokens must not be persisted in browser local storage.
Existing CIAM refresh-cookie and origin controls remain unchanged.

## Financial integrity

Available balance equals posted balance minus reserved balance.
The ledger computes authoritative balances using exact decimals.

Posting history is not payment lifecycle history.
A debit commitment does not establish external settlement.

No financial write privileges are expanded by these contracts.

## Error handling

Banking endpoints use RFC 9457 Problem Details with stable codes.
Existing CIAM error responses remain backward compatible.

Retry eligibility does not authorize automatic financial resubmission.
Uncertain payment outcomes must be reconciled using the original
idempotency key and authoritative transaction status.

## Acceptance boundaries

This draft establishes account and ledger read contracts and GMT/Wire payment interface contracts.
Payment processing remains a downstream implementation scope.

No runtime implementation, integrated payment acceptance,
security publication clearance or LIFE-M1 closure is implied.

## Requirements

FR-C01: Existing authentication contract reference.
FR-C02: Account discovery and balance contracts.
FR-C07: Financial posting history contract.
NFR-SE03: Customer ownership.
NFR-SE09: Input validation and error handling.
NFR-MA01: Application, domain and infrastructure separation.

Full customer journey traceability will be completed before
WBS-007.01 acceptance.


## GMT and Wire payment contracts

Quotation validates payment details and binds them to the
authenticated customer. It does not reserve or debit funds.

The customer must explicitly confirm the quotation. New
submissions require an unexpired quotation and an idempotency key.

HTTP 202 means durable acceptance, not successful settlement.

An identical retry must resolve to the original payment.
Idempotency lookup precedes quote-expiry checks for an already
accepted request. Conflicting reuse returns HTTP 409.

A payment quotation must not be consumed to create multiple
payments through different idempotency keys. Quote consumption
and durable acceptance require an atomic consistency boundary.

Payment status is owned by the respective payment service.
The ledger remains authoritative for financial postings.

Customer-visible states:

- PENDING: accepted, processing, recovering or uncertain.
- SUCCESSFUL: authoritative successful completion.
- REJECTED: conclusive rejection without unresolved commitment.
- FAILED: confirmed unsuccessful with required recovery complete.

AML precedes fraud assessment.

The approved financial posting model remains:

1. Reserve funds.
2. Atomically debit the customer, credit clearing and consume
   the reservation.
3. Submit externally.
4. Obtain authoritative confirmation.
5. Complete settlement accounting.

Compensating credit requires confirmed unsuccessful outcome.

## Additional requirements coverage

- FR-C03: GMT quotation, submission and status.
- FR-C04: Wire quotation, submission and status.
- FR-C05: Validation and explicit customer confirmation.
- FR-C06: Authoritative payment status.
- FR-C08: Degradation, uncertain outcomes and recovery.

## Downstream design obligations

The exact beneficiary field requirements, currency support,
currency-specific rounding rules, quote lifetime, idempotency
retention and provider-specific validation must be reconciled
with GMT and Wire service implementation requirements.

Contract schemas do not establish actual runtime security,
financial processing or recovery behaviour.

WBS-007 UI fixtures must be clearly identified as simulated
and must never be represented as completed payment integration.


## Security and lifecycle control baseline

See `security-lifecycle-controls.json` for the contract-level
security, financial integrity and resilience control catalogue.

These controls define required behaviour, not verified runtime
capabilities.

All banking responses require Cache-Control: no-store and an
opaque correlation identifier. Retry guidance does not override
idempotency requirements.

Problem Details responses constrain HTTP status, application
error code, problem type and retryability to the error catalogue.

Posting amounts are positive magnitudes with separate direction.
Reserved balances cannot be negative. Posted and available
balances retain signed decimal representation.

Existing CIAM logout and token expiry semantics remain unchanged.
Immediate revocation of previously issued stateless JWTs is
not claimed.

The exact cursor mechanism, currency rounding policy,
idempotency retention and quote expiry duration remain
implementation design obligations.


## Contract consistency review

Error responses are operation-specific. Read-only operations
do not advertise payment commitment errors.

An empty account collection is HTTP 200, not HTTP 404.
A quotation does not guarantee funds will remain available
when the customer submits a payment.

An identical accepted submission replay returns the original
acceptance receipt. Its PENDING state describes historical
acceptance, not the current payment lifecycle state.

Current status is retrieved from the payment status endpoint.

Posting history uses deterministic descending keyset pagination.
A stable opaque posting identifier represents an individual
journal-line identity. A journal identifier alone may not
uniquely identify a posting.

Cursors must be customer- and account-bound and protected
against tampering. Pagination does not promise a cross-page
point-in-time snapshot. Refresh from the first page to discover
newer postings ahead of the cursor boundary.

Exact cursor encoding and mapping to authoritative ledger
columns must be validated during WBS-007.02.

Downstream financial processing and compensation controls
remain implementation obligations. No runtime acceptance
is implied by contract definition.
