# RCA-015 — Regional latency and resource variation

## Record details

- Date: December 23, 2026
- Engineering issue: ISS-017
- GitHub issue: #65
- Originating activity: WBS-004.01
- Investigation activity: WBS-005
- Priority: Medium
- Responsible team: Infrastructure / SRE
- Status: Investigated; residual validation pending

## Problem statement

Final WBS-004.01 collector outage testing recorded:

| Measure | CA | US |
|---|---:|---:|
| P95 latency | 75.029 ms | 16.629 ms |
| Post-recovery memory | 58.47 MiB | 48.07 MiB |

The cause of the original regional difference was
not established.

## Business and technical impact

Both regions completed 300 of 300 measured outage
requests without observed restart or OOM termination.

No financial transaction loss was demonstrated or
assessed by this synthetic reference-service test.

Unexplained latency and resource variation could
affect future capacity and resilience assessments.

## Investigation methodology

WBS-005 reused historical outage and recovery evidence
and performed an independent component resource benchmark.

The benchmark included:

- One 60-second idle measurement window.
- Two 30-second closed-loop load cycles.
- Four load workers per region.
- Independent regional load-generator containers.
- HTTP client initialization before measurement.
- Twelve warm-up requests per region per cycle.
- Separate application and generator CPU quotas.
- Concurrent resource sampling.
- Fifteen-second post-load recovery observation.

## Retest results

| Measure | Cycle 1 CA | Cycle 1 US | Cycle 2 CA | Cycle 2 US |
|---|---:|---:|---:|---:|
| Successful HTTP requests | 13699 | 12677 | 13125 | 12548 |
| P95 latency (ms) | 56.305 | 64.425 | 57.336 | 63.622 |
| CPU median (%) | 48.976 | 48.871 | 48.918 | 48.934 |
| Throttled periods (%) | 100 | 100 | 100 | 100 |
| Sampled memory maximum (MiB) | 59.781 | 61.805 | 60.141 | 60.125 |

All 52,049 measured requests returned HTTP 200.

The regional P95 difference was 8.120 ms in cycle 1
and 6.286 ms in cycle 2, with US slower in both cycles.

The original outage benchmark and the new closed-loop
benchmark used different workload and collector
availability conditions.

The results are not directly equivalent and do not
establish that the original anomaly was resolved.

## Confirmed findings

Both reference services approached their configured
0.5-core CPU quotas during the tested load cycles.

Both experienced throttling in every measured CPU
scheduling period during both cycles.

The collector and independent load generators recorded
no throttled periods during these load cycles.

CPU quota saturation is confirmed for the new workload.
It is not established as the root cause of the original
regional outage latency difference.

## Memory observations

| Component | Idle median MiB | Load sampled maximum MiB |
|---|---:|---:|
| CA reference service | 49.285 | 60.141 |
| US reference service | 49.883 | 61.805 |
| OTel Collector | 29.895 | 40.301 |

Both application working sets returned close to their
idle medians during the sampled recovery windows.

The collector retained approximately 10 MiB above its
initial idle median after load.

No memory leak was established.

Historical outage and recovery snapshots were reviewed.
No additional collector outage was introduced.

## Unresolved hypotheses

- Health-check process creation may contribute to
  periodic idle memory fluctuations and CPU throttling.
- Host scheduling and background exporter activity
  may contribute to latency variability.
- Collector initialization and backlog processing
  may introduce transient resource pressure.

These hypotheses have not been causally established.

The original regional latency root cause remains
unresolved.

## Corrective and preventive treatment

- Retain the corrected HTTP client warm-up methodology.
- Separate workload-generator and application resources.
- Record CPU throttling alongside latency measurements.
- Retain existing memory allocations and CPU quotas.
- Apply component memory tuning guidelines of 70 percent
  normal and 85 percent peak as non-mandatory guidance.
- Reassess resource pressure during banking service
  implementation and integrated performance validation.

No permanent runtime tuning was applied.

## ISS-017 acceptance assessment

| Criterion | Disposition |
|---|---|
| Repeatable idle and peak baselines | Partial: one idle window, two load cycles |
| Regional latency investigation | Investigated; original cause unresolved |
| CPU contention and throttling | Assessed for tested workload |
| Outage and recovery memory | Historical sampled evidence reviewed |
| Generator and application overhead | Separately measured |
| Confirmed causes and hypotheses | Documented in this RCA |
| Original performance criteria | Retained without relaxation |

## Residual risks and validation

- Independent idle-window repeatability remains pending.
- Absolute instantaneous memory peaks are unverified.
- Original regional latency causality remains unresolved.
- Collector startup under continuous traffic remains
  outside the demonstrated test coverage.
- Integrated banking workload performance remains pending.
- Observability backend resource feasibility remains
  dependent on ISS-018.

ISS-017 is proposed to remain open with residual
validation pending.

No risk acceptance, issue closure, security exemption,
deployment authorization or full-stack feasibility
acceptance is implied.

## Evidence references

- WBS-004.01 acceptance evidence
- WBS-004.03 interim acceptance evidence
- RCA-003 — HTTP client initialization
- RCA-004 — Exporter DNS timeout
- RCA-014 — Resource measurement method failure
- Consolidated WBS-005 evidence package

Formal repository publication remains subject to
publication assurance and hosted CI.
