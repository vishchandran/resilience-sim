# WBS-007.04 — Customer Payment UI Wireframe

**Document type:** Retrospective implemented-interface record

**Activity:** GMT and Wire submission and status UI

**Validation date:** 2026-12-26

## 1. Purpose and scope

This document records the implemented customer payment
interface against the approved GMT and Wire wireframes.
Screenshots were captured from the actual React components
using isolated Chrome browser automation and synthetic fixtures.

No live financial transactions were executed.

## 2. Customer journey

1. Select a source account and enter payment details.
2. Enter beneficiary and payment purpose information.
3. Retrieve and review a quotation.
4. Review exchange rate, fees and total debit.
5. Explicitly confirm and submit the payment.
6. Receive a pending acceptance receipt.
7. Retrieve the latest payment status.

Wire additionally requires a bank identifier and
beneficiary address.

## 3. Presentation and financial controls

- Currency-aware monetary display.
- Four-decimal monetary API precision retained.
- Eight-decimal exchange-rate precision retained.
- Exact decimal financial consistency validation.
- Explicit confirmation and quote expiry controls.
- Duplicate submission prevention.
- Original idempotency key retained during recovery.
- Pending acceptance distinguished from successful completion.
- Retry-After controls and customer feedback.
- Responsive desktop and mobile presentation.

## 4. Implemented interface

### Global Money Transfer

#### Payment details

![Global Money Transfer — Payment details](assets/gmt-normal-desktop-details.png)

#### Quotation review

![Global Money Transfer — Quotation review](assets/gmt-normal-desktop-quote.png)

#### Pending receipt

![Global Money Transfer — Pending receipt](assets/gmt-normal-desktop-pending.png)

#### Successful status

![Global Money Transfer — Successful status](assets/gmt-normal-desktop-successful.png)

#### Uncertain outcome

![Global Money Transfer — Uncertain outcome](assets/gmt-uncertain-desktop-uncertain.png)

#### Insufficient funds

![Global Money Transfer — Insufficient funds](assets/gmt-rejected-desktop-rejected.png)

#### Rate limiting

![Global Money Transfer — Rate limiting](assets/gmt-throttled-desktop-rate-limited.png)

#### Mobile payment details

![Global Money Transfer — Mobile payment details](assets/gmt-normal-mobile-details.png)

#### Mobile quotation

![Global Money Transfer — Mobile quotation](assets/gmt-normal-mobile-quote.png)

#### Mobile pending receipt

![Global Money Transfer — Mobile pending receipt](assets/gmt-normal-mobile-pending.png)

#### Mobile successful status

![Global Money Transfer — Mobile successful status](assets/gmt-normal-mobile-successful.png)

### International Wire Payment

#### Payment details

![International Wire Payment — Payment details](assets/wire-normal-desktop-details.png)

#### Quotation review

![International Wire Payment — Quotation review](assets/wire-normal-desktop-quote.png)

#### Pending receipt

![International Wire Payment — Pending receipt](assets/wire-normal-desktop-pending.png)

#### Successful status

![International Wire Payment — Successful status](assets/wire-normal-desktop-successful.png)

#### Uncertain outcome

![International Wire Payment — Uncertain outcome](assets/wire-uncertain-desktop-uncertain.png)

#### Insufficient funds

![International Wire Payment — Insufficient funds](assets/wire-rejected-desktop-rejected.png)

#### Rate limiting

![International Wire Payment — Rate limiting](assets/wire-throttled-desktop-rate-limited.png)

#### Mobile payment details

![International Wire Payment — Mobile payment details](assets/wire-normal-mobile-details.png)

#### Mobile quotation

![International Wire Payment — Mobile quotation](assets/wire-normal-mobile-quote.png)

#### Mobile pending receipt

![International Wire Payment — Mobile pending receipt](assets/wire-normal-mobile-pending.png)

#### Mobile successful status

![International Wire Payment — Mobile successful status](assets/wire-normal-mobile-successful.png)

## 5. Validation and acceptance disposition

| Validation | Result |
|---|---|
| Frontend regression | 266/266 PASS |
| Banking contract regression | 649/649 PASS |
| Actual Chrome browser scenarios | 10/10 PASS |
| Combined functional checks | 925/925 PASS |
| Monetary formatting observations | Zero |
| Mobile horizontal overflow | PASS |
| Final manual visual walkthrough | Owner elected to skip |

The manual walkthrough is not recorded as passed.
Automated browser validation and captured screenshots
provide the implemented-interface evidence.

## 6. Integration limitations

Payment activation remains disabled by default.
Synthetic fixtures are validation-only and are not a
production fallback.

Actual GMT and Wire processing, financial posting,
external settlement and end-to-end integration remain
subject to downstream WBS acceptance.

LIFE-M1 remains HOLD. No release authorization is implied.
