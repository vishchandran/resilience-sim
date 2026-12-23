# WBS-004.01 — OpenTelemetry Foundation Evidence

## Scope

Engineering development and local validation evidence for
the Enterprise Resilience Simulation Program.

| Evidence group | Coverage |
|---|---|
| 01-runtime | Runtime, regional isolation, telemetry, outage and recovery |
| 02-performance-investigation | Latency investigations and exporter timeout |
| 03-telemetry-hardening | Middleware, lifecycle and log metadata regression |
| 04-security-assessment | Scanner failure investigation and verified assessments |
| 05-continuous-monitoring | Inventory, image identity, monitoring and regression |

## Evidence interpretation

- Failed experiments are retained alongside corrective actions.
- Diagnostic measurements are distinguished from acceptance baselines.
- Vulnerability assessments represent point-in-time results.
- Local development evidence does not establish hosted CI acceptance.
- Image publication and production deployment are not authorized.
- Performance results are component-level, not integrated banking SLA evidence.

## Integrity and privacy

The publication copy contains one documented privacy redaction.
Original diagnostic evidence remains unchanged.

See redactions.json for the affected file and original and
publication SHA-256 identifiers.

The checksums.json manifest covers the publication evidence
and its supporting documentation, excluding the manifest itself.

Checksums establish file integrity, not independent authenticity.
