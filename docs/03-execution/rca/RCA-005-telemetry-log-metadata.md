# RCA-005 — Incorrect Telemetry Log Metadata

## 1. Incident overview

| Attribute | Detail |
|---|---|
| Identified | During WBS-004.01 validation |
| Classification | Observability data-quality defect |
| Technical status | Corrected |
| Governance status | Pending acceptance |

## 2. Problem statement

Exported telemetry logs contained epoch timestamps and
unspecified numeric severity despite INFO severity text.

Incorrect metadata could compromise chronological ordering,
incident timelines, severity filtering and time-window queries.

Downstream storage and alerting impact was not tested.

## 3. Confirmed root cause

The direct OpenTelemetry SDK log emission omitted explicit
event timestamps and numeric severity values.

## 4. Corrective actions

- Supply event timestamps using time.time_ns().
- Supply supported OpenTelemetry SeverityNumber values.
- Preserve trace and span correlation.
- Retain INFO classification for responses below HTTP 500.
- Classify HTTP 500 and above as ERROR.

## 5. Regression results

Four dedicated metadata tests passed:

- Timestamp within the measured request window.
- HTTP 200 INFO severity.
- HTTP 404 INFO severity.
- HTTP 500 ERROR severity.

The combined packaged reference-service regression passed
33 of 33 tests.

Final runtime correlation validated timestamps and INFO
severity for normal and recovered requests in both regions.

ERROR severity was validated through unit testing rather
than a final live HTTP 500 scenario.

## 6. Preventive actions

Retain metadata regression in the engineering test suite.

Validate downstream ingestion, timestamp interpretation and
severity filtering during WBS-004.02 and WBS-004.03.

## 7. Evidence

- [Metadata correction](../evidence/WBS-004.01/03-telemetry-hardening/log-metadata-fix.txt)
- [Metadata regression](../evidence/WBS-004.01/03-telemetry-hardening/log-metadata-regression.txt)
- [Final assurance](../evidence/WBS-004.01/01-runtime/final-assurance.txt)
