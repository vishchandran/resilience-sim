# RCA-003 — HTTP Client Initialization and Latency Anomaly

## 1. Incident overview

| Attribute | Detail |
|---|---|
| Investigation period | December 21–23, 2026 |
| Activity | WBS-004.01 |
| Environment | Local ARM64 simulation |
| Classification | Test engineering defect |
| Technical status | Corrected |
| Governance status | Pending acceptance |

## 2. Problem statement

Initial load tests reported first-batch latency approaching
two seconds, including when OpenTelemetry was disabled.

The anomaly compromised the validity of the component
performance baseline. No production customer impact occurred.

## 3. Root cause

Concurrent requests triggered redundant lazy HTTP opener
initialization within the Python load generator.

The load generator operated under a 0.5 CPU limit.
CPU contention and throttling contributed to the observed delay,
although their independent contribution was not quantified.

The original test verified application readiness but did not
establish load-generator initialization readiness before measurement.

The dominant delay occurred before application middleware execution.

OpenTelemetry was not the confirmed cause of this first-batch anomaly.

## 4. Investigation results

| Client configuration | First-batch median |
|---|---:|
| Standard lazy initialization | 1,692.75 ms |
| Preinitialized HTTP opener | 8.13 ms |
| Explicit no-proxy opener | 58.33 ms |
| Raw socket diagnostic | 6.25 ms |

Preinitialization reduced the observed first-batch median
by approximately 99.52 percent in the controlled comparison.

These are diagnostic measurements, not banking SLA results.

## 5. Corrective actions

- Preinitialize the HTTP client before concurrent execution.
- Establish client and application readiness.
- Separate warm-up requests from measured requests.
- Use independent load generators.
- Separate cold-start, steady-state, outage and recovery measurements.

## 6. Validation

The final collector outage test completed 300 measured requests
per region without request failure or application restart.

The corrected methodology removed the previously observed
multi-second first-batch initialization anomaly.

## 7. Preventive actions

Future performance assessments must record client readiness,
warm-up boundaries, resource constraints and measurement scope.

Client-side resource contention must be distinguished from
application and infrastructure latency.

## 8. Residual limitations

Regional tail-latency differences remain under investigation.

The controlled comparison used numeric IP addresses and does
not establish general hostname resolution performance.

WBS-005 must assess resource contention and repeatability
under [ISS-017](https://github.com/vishchandran/resilience-sim/issues/65).

## 9. Evidence

- [HTTP client comparison](../evidence/WBS-004.01/02-performance-investigation/http-client-comparison.txt)
- [Execution analysis](../evidence/WBS-004.01/02-performance-investigation/execution-analysis.txt)
- [Final assurance](../evidence/WBS-004.01/01-runtime/final-assurance.txt)

Technical correction is locally verified.
Formal governance acceptance remains pending.
