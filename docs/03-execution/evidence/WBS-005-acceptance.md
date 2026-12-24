# WBS-005 — Foundation Resource Feasibility

## 1. Acceptance scope

Assessment date: December 23, 2026.

Status: Proposed component-level acceptance.

This assessment covers the implemented foundation
components and current host infrastructure.

It does not establish integrated banking workload,
production readiness or full-stack capacity acceptance.

## 2. WBS-005.01 — Idle and peak memory

The corrected resource measurement method uses the
Docker Engine statistics API rather than shell utilities
inside target containers.

One 60-second idle window and two 30-second closed-loop
load cycles were completed.

All 52,049 measured synthetic HTTP requests returned
HTTP 200.

| Component | Allocation MiB | Idle median MiB | Load sampled maximum MiB | Load allocation consumed |
|---|---:|---:|---:|---:|
| CA reference service | 96 | 49.285 | 60.141 | 62.65% |
| US reference service | 96 | 49.883 | 61.805 | 64.38% |
| OTel Collector | 128 | 29.895 | 40.301 | 31.49% |

The combined runtime container limit was 320 MiB.

The aggregate idle working-set median was 129.019 MiB,
with a sampled maximum of 142.301 MiB.

The highest sampled aggregate runtime working set
across the measured load and recovery windows was
158.469 MiB.

No monitored container restart or OOM termination
was observed.

Historical foundation resource evidence and collector
outage and recovery observations were reviewed.

Independent idle-window repeatability and absolute
instantaneous memory peaks remain unverified.

## 3. WBS-005.02 — ARM64, CPU and storage

| Measure | Result |
|---|---:|
| Physical host memory | 16 GiB |
| Docker memory | 7934.29 MiB |
| Docker CPU allocation | 8 cores |
| Available host storage | 62 GiB |
| Inspected native ARM64 images | 10 of 10 |
| Planned allocation units | 66 |
| Planned memory allocation | 6816 MiB |
| Nominal memory headroom | 1118.29 MiB |

The service inventory reconciles exactly with the
approved architecture estimate.

Allocation units are not necessarily physical containers.

The planned allocation represents 85.91 percent of
Docker memory capacity.

If simultaneously consumed in full, the allocation
exceeds the approved normal threshold by 468.57 MiB
and remains below the peak threshold by 324.86 MiB.

This is an existing architecture feasibility risk,
not a newly identified baseline discrepancy.

Both reference services reached their configured
CPU quota under the tested load.

Both experienced throttling in every measured CPU
scheduling period in both load cycles.

The estimated combined consumption of the three
runtime components and two load generators represented
14.75 and 14.82 percent of Docker CPU capacity.

These estimates are sums of component CPU medians,
not direct measurements of aggregate host utilization.

Current storage headroom exceeds the approved
minimum of 20 GB.

Persistent storage growth, WAL and telemetry retention
remain subject to incremental validation.

Image architecture inspection does not establish
security qualification or deployment authorization.

## 4. WBS-005.03 — Tuning and feasibility

The Program Owner agreed to the following component
memory tuning guidelines:

- Normal workload: target at most 70 percent of allocation.
- Peak workload: target at most 85 percent of allocation.

These are engineering guidelines, not mandatory
acceptance gates.

The existing Docker thresholds remain unchanged:

| Resource | Normal | Peak |
|---|---:|---:|
| Memory | 80% | 90% |
| CPU | 70% | 85% |
| Available host storage | At least 20 GB | At least 20 GB |

All three monitored components remained below the
proposed peak memory guideline in the sampled load.

Idle observations do not establish normal banking
workload acceptance.

### Engineering disposition

- Retain reference-service memory allocations of 96 MiB.
- Retain collector memory allocation of 128 MiB.
- Retain existing component CPU quotas.
- Monitor CPU saturation during banking implementation.
- Retain existing Docker resource allocations.
- Do not prune images, volumes or build caches.
- Reassess capacity incrementally as services are added.

No permanent tuning or runtime configuration changes
were applied.

## 5. Root cause analysis

RCA-014 establishes a confirmed benchmark measurement
method defect and validates the corrected approach.

RCA-015 records the regional latency investigation,
confirmed CPU quota saturation under the new workload,
unresolved original causality and residual hypotheses.

ISS-017 remains open with residual validation pending.

ISS-018 remains open pending compliant observability
backend images and runtime validation.

No issue closure or residual risk acceptance is implied.

## 6. Architecture validation coverage

| Reference | Current disposition |
|---|---|
| CAP-V01 | Current host and Docker baseline assessed |
| CAP-V02 | Implemented component memory assessed; broader coverage pending |
| CAP-V03 | Historical PostgreSQL evidence reviewed; integrated feasibility pending |
| CAP-V04 | Durable messaging validation pending |
| CAP-V05 | Operational persistence validation pending |
| CAP-V06 | Ten local image architectures inspected; broader compatibility pending |
| CAP-V07 to CAP-V09 | Integrated workload validation pending |
| CAP-V10 | Full payment trace coverage pending |
| CAP-V11 | Regional failover capacity pending |
| CAP-V12 | Rolling deployment capacity pending |
| CAP-V13 | Current storage assessed; growth and retention pending |
| CAP-V14 | Testing-plane removal savings pending |
| CAP-V15 | Licensing and usage verification pending |

No original performance, security, financial-integrity
or resilience requirement has been relaxed.

## 7. Evidence integrity and retention

Supporting benchmark implementations, resource samples,
summaries and assessment transcripts are retained under
the WBS-005 evidence directory.

The checksum manifest records original and retained
file hashes and any whitespace normalization.

Original per-request load records, raw idle API
snapshots and generator state records are not duplicated
in this repository package.

Their original hashes are retained in the source
benchmark checksum inventories.

The source checksum inventories describe the complete
original datasets, not only the selected retained files.

Original datasets remain in local temporary storage.
Independent backup and long-term availability have not
been established.

## 8. Acceptance and governance

The technical assessment supports continued incremental
implementation within the approved architecture.

Formal WBS completion remains subject to publication
assurance, hosted CI and Program Owner confirmation.

Final effort reporting remains pending.

This document does not authorize the Foundation Ready
milestone, integrated performance acceptance, risk
acceptance, image publication or issue closure.

No governance register or architecture baseline has
been modified.
