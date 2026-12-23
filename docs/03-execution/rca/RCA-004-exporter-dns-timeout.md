# RCA-004 — OpenTelemetry Exporter DNS Timeout

## 1. Incident overview

| Attribute | Detail |
|---|---|
| Investigation period | December 21–23, 2026 |
| Activity | WBS-004.01 |
| Classification | Dependency timeout limitation |
| Technical status | Mitigated |
| Governance status | Residual limitation pending review |

## 2. Problem statement

During collector unavailability, telemetry export operations
exceeded the configured two-second exporter timeout.

Observed export durations were approximately five seconds.

This could delay background telemetry processing and contribute
to queue saturation and telemetry loss.

## 3. Confirmed root cause

Blocking hostname resolution through socket.getaddrinfo
occurred outside the effective transport connection timeout.

The Docker DNS lookup consumed approximately five seconds
before returning an error.

No TCP connection was attempted in the failed hostname scenario.

The exact internal reason for the Docker DNS resolution duration
was not independently established.

## 4. Diagnostic results

| Scenario | Median export duration |
|---|---:|
| Collector available, hostname | 7.66 ms |
| Collector unavailable, hostname | 5,012.53 ms |
| Collector unavailable, numeric IP | 2,014.84 ms |

Numeric IP testing isolated the connection timeout from
hostname resolution. Static collector IP addressing was not
adopted as a corrective architecture.

## 5. Corrective and mitigating actions

- Retain service discovery through the collector hostname.
- Keep export processing outside synchronous request handling.
- Configure bounded trace and log queues.
- Configure exporter transport timeouts.
- Isolate telemetry exceptions from application execution.
- Validate collector outage and subsequent recovery.

## 6. Retest

During the final collector outage assessment:

- CA: 300 of 300 measured requests succeeded.
- US: 300 of 300 measured requests succeeded.
- Neither application restarted or experienced an observed OOM.
- Export failures were observable.
- Trace, metric and log export resumed after collector recovery.

## 7. Residual limitations

The configured exporter timeout is not a guaranteed
end-to-end deadline covering DNS resolution.

Telemetry loss during collector unavailability was not quantified.

The component-level test does not establish integrated banking
availability or production-scale queue behaviour.

Further timeout-boundary assessment is registered as
[ISS-016](https://github.com/vishchandran/resilience-sim/issues/64)
and approved for WBS-004.03.

## 8. Evidence

- [Exporter timeout investigation](../evidence/WBS-004.01/02-performance-investigation/exporter-timeout-diagnostic.txt)
- [Exporter recovery](../evidence/WBS-004.01/02-performance-investigation/exporter-recovery.txt)
- [Final assurance](../evidence/WBS-004.01/01-runtime/final-assurance.txt)

No residual risk acceptance is implied by this record.
