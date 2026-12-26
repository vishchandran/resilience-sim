# Customer Banking UI — Wireframe Record

**Activity:** WBS-007.03 — Build customer login and account UI
**Record type:** Retrospective design and implementation record
**Status:** Owner visual acceptance recorded; local engineering validated

## 1. Purpose

Document the customer login and account experience reviewed
during WBS-007.03, including desktop and mobile layouts.

The illustrations are reconstructed wireframes, not captured
browser screenshots. All displayed financial data is synthetic.

## 2. Customer login

### Desktop

![Desktop customer login](assets/customer-login-desktop.svg)

### Mobile

![Mobile customer login](assets/customer-login-mobile.svg)

The customer authenticates through the secured CIAM customer
authentication boundary. Passwords are not retained in browser
storage. Access credentials remain in application memory.

Authentication failures use generic customer-facing messages.
Session refresh and logout are handled through CIAM.

## 3. Customer accounts

### Desktop

![Desktop customer accounts](assets/customer-accounts-desktop.svg)

### Mobile

![Mobile customer accounts](assets/customer-accounts-mobile.svg)

The account dashboard supports account selection, available
balance, posted balance, reserved balance, transaction history,
refresh, and paginated posting history.

GMT and Wire navigation are reserved for WBS-007.04.
They do not represent implemented payment submission journeys.

## 4. Customer journey

```mermaid
flowchart TD
    A[Customer login] --> B{Authentication successful?}
    B -->|No| C[Generic authentication error]
    C --> A
    B -->|Yes| D[Retrieve owned accounts]
    D --> E{Accounts available?}
    E -->|No| F[Empty account state]
    E -->|Yes| G[Select account]
    G --> H[Retrieve balance and posting history]
    H --> I[Display account dashboard]
    I --> J[Refresh or load more]
    J --> H
    I --> K[Logout]
    K --> A
    I --> L[Session expiry]
    L --> A
```

## 5. Design and financial presentation controls

| Area | Design treatment |
|---|---|
| Layout | Responsive desktop and mobile |
| Visual style | Slate, navy, blue and green |
| Currency | Currency-aware customer display precision |
| Financial accuracy | Exact decimal API values preserved |
| Available balance | Distinguished from posted and reserved balances |
| History | Debit and credit direction clearly identified |
| Pagination | Opaque cursor; duplicate posting protection |
| Loading | Explicit pending state |
| Empty results | Explicit account or posting empty state |
| Errors | Sanitized customer-facing messages |
| Session expiry | Return to authentication |
| Logout | Clear local session and revoke refresh credential |

The illustrative CAD values are displayed to two decimal
places. API financial values retain their contract precision.
Display rounding does not change ledger amounts.

## 6. Architecture boundaries

- React and TypeScript implement customer presentation.
- NGINX hosts the static frontend.
- HAProxy provides secured customer ingress.
- CIAM owns customer authentication and session lifecycle.
- API Gateway provides authorized banking API access.
- Account Ledger owns balances and posting history.
- PostgreSQL provides service-owned persistence.

The frontend has no direct database access and does not
implement independent ledger accounting logic.

## 7. Acceptance and limitations

The Program Owner approved the customer visual preview
during WBS-007.03 and requested this retrospective record.

The wireframes describe the reviewed layout and implemented
functional scope. They are not pixel-exact reproductions.

Actual authentication and banking API integration were
validated through the deployed HTTPS customer ingress.

Live browser journey execution remains deferred to WBS-007.05.
GMT and Wire submission and status journeys remain within
WBS-007.04.

This document does not establish production readiness,
regional failover, full-stack capacity or LIFE-M1 acceptance.
