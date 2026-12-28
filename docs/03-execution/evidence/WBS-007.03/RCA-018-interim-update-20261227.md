# RCA-018 — Gateway OOM and Integrated Memory Capacity

## Investigation status

| Attribute | Disposition |
|---|---|
| Engineering issue | [ISS-022 / GitHub #95](https://github.com/vishchandran/resilience-sim/issues/95) |
| Originating activity | WBS-007.03 |
| Status | Open |
| Priority | High |
| Owner | Infrastructure/SRE |
| Governance decision | DEC-036 |
| Reporting cutoff | December 27, 2026 |
| Additional investigation effort | 4 hours |
| Resumption point | Step 9D.4 |

## Confirmed observations

- Gateway container exit code 137 and OOMKilled were confirmed.
- The configured memory allocation was 64 MiB.
- Operational recovery was validated without changing the image or allocation.
- Subsequent isolated testing completed 1,003 successful requests.
- A persistent memory leak has not been established.

## Root cause assessment

Concurrent diagnostic Python execution is a suspected contributor to the original OOM event. Attribution remains unconfirmed.

Integrated runtime memory overhead requires further investigation. Available evidence does not establish that a 96 MiB allocation is necessary or that a resource increase would resolve the underlying condition.

## Outstanding investigation

1. Establish a passive integrated runtime memory baseline.
2. Compare isolated and integrated configurations.
3. Attribute memory consumption under controlled CIAM and ledger workloads.
4. Identify material corrective measures.
5. Complete applicable functional, capacity and security regression.
6. Establish evidence-based engineering acceptance.

Diagnostic Python execution inside the live gateway is excluded from the investigation method.

## Delivery and security disposition

PR #87 remains on HOLD pending RCA evidence and updated candidate qualification.

WBS-007 engineering completion does not constitute integrated gateway capacity acceptance.

RCA-018 is an independent engineering investigation. No automatic restriction on unrelated WBS activities has been established.

No resource increase, security exception, risk acceptance or RCA closure is authorized.

## Evidence retention

The original RCA and associated checksum manifest remain in controlled local engineering evidence storage.

The accompanying evidence record captures the original RCA SHA-256 fingerprint and governance disposition. Raw runtime evidence is not reproduced in this interim publication.

This document supplements the original investigation record; it does not replace or close it.
