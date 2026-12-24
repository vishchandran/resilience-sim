# RCA-013 — Telemetry Verification Method

## 1. Incident identification

- Date: December 23, 2026
- Related activity: WBS-004.03
- Related engineering issue: ISS-016
- Classification: Test-method defect
- Status: Corrective assessment validated

## 2. Problem statement

The original outage experiment reported zero observed
trace identifiers across baseline, outage and recovery
phases, despite successful application requests.

## 3. Impact

All 720 synthetic requests returned HTTP 200.
Neither regional application experienced an observed
restart or out-of-memory termination.

The incorrect assertion prevented reliable interpretation
of telemetry delivery and recovery.

## 4. Investigation

The captured collector output contained aggregate span,
log-record and metric counts rather than individual
trace identifiers.

Collector lifecycle events and aggregate exporter
counts were inspected without repeating the outage.

## 5. Confirmed root cause

The verification script searched for individual trace
identifiers in aggregate collector debug output.

The evidence format did not support the assertion.

This explains the zero identifier matches. It does not
establish exact individual telemetry delivery.

## 6. Corrective action

The original evidence was preserved and its checksums
verified.

A corrected assessment reconciled aggregate exporter
counts using collector lifecycle events and batch sizes.

## 7. Retest and validation

- Baseline: 40 spans and 40 log records.
- Apparent recovered backlog: 384 spans and 384 logs.
- Recovery: 40 spans and 40 log records.
- Metric export resumed following restoration.
- Collector unavailability: 14.005 seconds.
- Original evidence checksum verification: PASS.

No additional application changes were required.

## 8. Preventive action

Future correlation tests must verify the collector
output format before executing identifier assertions.

Aggregate counts must not be represented as exact
record-level delivery or loss measurements.

## 9. Residual limitations

The apparent outage delivery deficit was 256 records
per signal, based on inferred phase attribution.

Exact unique-record loss, regional attribution and
collector memory limiter activation were not established.

The original DNS timeout limitation remains mitigated
through asynchronous export and bounded queues.

## 10. Evidence

See ../evidence/WBS-004.03/ for the preserved assessment,
resource snapshots and evidence integrity manifest.

Full backend-dependent correlation remains subject to
WBS-004.02 and ISS-018.
