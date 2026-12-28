# Customer journey integration harnesses

## Scope

WBS-007.05 validates customer journeys through the actual
React application and production HTTP client implementations.

- CJ-001: actual deployed authentication and banking retrieval.
- CJ-002: controlled GMT journey.
- CJ-003: controlled Wire journey.
- CJ-004: controlled uncertain submission recovery.

These harnesses are manual engineering validation tools.
They are not production runtime components or automatic
hosted CI entry points.

## Controlled execution

Use an isolated copy of the frontend with its existing
locked dependencies. Enable payments only in that copy.

Provide:

- PW: absolute path to the installed Playwright module.
- CHROME_EXECUTABLE: absolute path to the Chrome executable.
- RESULTS: existing protected output directory.
- JOURNEY_TLS_KEY: temporary validation TLS key path.
- JOURNEY_TLS_CERT: temporary validation TLS certificate path.

Use the supplied Vite configuration from the isolated
frontend directory. Bind only to 127.0.0.1:5178.

All authentication and banking API responses are intercepted.
External origins are rejected. No real payment service is used.

The controlled browser context accepts its temporary
validation certificate. This is not production TLS policy.

## Actual execution

Do not execute directly against an arbitrary environment.

A separately reviewed orchestration script must establish:

- Explicit Program Owner authorization.
- Exact running container identity and resource checks.
- A verified certificate chain and hostname.
- A certificate-specific SHA-256 SPKI pin.
- A dedicated protected evidence directory.
- An external gateway memory monitor and abort mechanism.
- A continuously refreshed monitor-ready heartbeat.
- A 60 MiB observed gateway memory abort threshold.
- Post-execution identity, restart and resource checks.

Required environment variables:

PW, CHROME_EXECUTABLE, H, R, HOST, PIN,
AUTHORIZE_ACTUAL_JOURNEY.

HOST must be customer-01.ca.dev.resilience.internal.
AUTHORIZE_ACTUAL_JOURNEY must be YES.

H is the protected evidence directory.
R is the external validation runtime directory.

The external monitor must refresh H/monitor-ready at
intervals shorter than ten seconds and create H/ABORT
on any safety violation. The heartbeat is a liveness
check, not proof that the monitor implements correct policy.

Only five application requests are permitted:
one login, one account list, one balance, one history
and one logout. No payment requests are authorized.

Do not publish credentials, private keys, browser storage,
raw sensitive diagnostics or runtime configuration.

## Evidence provenance

The accepted December 27, 2026 execution used the original
locally retained harnesses.

The repository candidates incorporate portability changes,
controlled logout synchronization and additional execution
guards. These changes require separate validation before
reuse. Historical execution results are not represented as
execution results of the modified candidates.

The actual harness is not a standalone orchestration tool.
A portable external monitor and launcher remain outstanding.
