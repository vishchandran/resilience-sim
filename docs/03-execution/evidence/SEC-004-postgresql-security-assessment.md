# SEC-004 — Managed PostgreSQL Security Assessment

## 1. Assessment context

- Assessment date: December 20, 2026 (EST)
- Related issues: ISS-003 / GitHub #30, ISS-004 / GitHub #31
- Implementation baseline: cf3dfc6
- Platform: Linux ARM64
- PostgreSQL version: 17.12
- Integrated execution: 20261221T023958Z-60930

## 2. Engineering validation

The managed PostgreSQL derivative replaces the upstream bundled
gosu binary with the Alpine-managed package.

Implemented controls:

- Centralized base-image inventory.
- Alpine package refresh during image builds.
- Package-managed privilege-switching utility.
- SCRAM authentication defaults for newly initialized databases.
- PostgreSQL functional regression.
- CIAM and gateway integration regression.
- SEC-004 automated patch discovery and regression integration.

Validation results:

| Control | Result |
|---|---|
| PostgreSQL functional regression | 20/20 PASS |
| CIAM integration regression | 34/34 PASS |
| Gateway interoperability regression | 24/24 PASS |
| Reference-service regression | 10/10 PASS |
| Integrated functional regression | 88/88 PASS |
| Trivy managed image assessment | Zero detected findings |
| Independent Go binary assessment | FAILED |
| Execution cleanup | PASS |

## 3. Independent security assessment

The Alpine-managed gosu package is version 1.19-r6,
compiled using Go 1.27.3.

Binary SHA-256:

    db7e45145c397db2306c5c6aa0f2cd53529b43c6447049bbd7efd5e3a8694c74

Independent assessment:

- Scanner: govulncheck v1.11.0
- Assessment mode: binary
- Vulnerability database updated: December 16, 2026
- Exit code: 3
- Detected vulnerabilities: 8

| Advisory | Component | Installed | Fixed version |
|---|---|---|---|
| GO-2026-7052 | Go standard library | 1.27.3 | 1.27.5 |
| GO-2026-7051 | Go standard library | 1.27.3 | 1.27.5 |
| GO-2026-7049 | Go standard library | 1.27.3 | 1.27.5 |
| GO-2026-7039 | Go standard library | 1.27.3 | 1.27.5 |
| GO-2026-7038 | Go standard library | 1.27.3 | 1.27.5 |
| GO-2026-7037 | Go standard library | 1.27.3 | 1.27.5 |
| GO-2026-6859 | Go standard library | 1.27.3 | 1.27.4 |
| GO-2026-6686 | moby/sys/user | v0.1.0 | v0.4.1 |

Binary-mode findings do not independently establish runtime
exploitability. They remain unresolved security findings.

## 4. Upstream patch availability

Alpine 3.25 provides Go 1.27.5-r0, but the available gosu
package remains 1.19-r6.

Updating the compiler alone does not remediate an existing
compiled binary.

## 5. Approved remediation approach

Retain the Alpine-managed gosu implementation and monitor
upstream package remediation through the parallel security
engineering workstream.

Do not introduce a custom-maintained gosu build at this stage.

This decision does not constitute vulnerability risk acceptance,
production approval, or authorization to publish PostgreSQL.

## 6. Release disposition

| Control | Disposition |
|---|---|
| Local functional acceptance | PASS |
| Hosted engineering acceptance | Pending |
| Independent security clearance | NOT ESTABLISHED |
| PostgreSQL publication | BLOCKED |
| Production deployment | NOT AUTHORIZED |
| ISS-003 closure | NOT AUTHORIZED |
| ISS-004 closure | NOT AUTHORIZED |

## 7. Security enhancement

The independent assessment identified a container scanner
coverage gap.

Track automated Go binary assessment and cross-scanner release
enforcement as a parallel security engineering enhancement.

Zero findings from one scanner must not override unresolved
findings from another applicable assessment.

Routine security remediation proceeds alongside planned WBS
delivery. Mandatory release gates remain enforceable.

## 8. Closure criteria

- Obtain an upstream-remediated privilege-switching binary.
- Independently verify applicable Go vulnerability remediation.
- Repeat PostgreSQL and dependent application regression.
- Satisfy applicable security release policies.
- Retain source-bound acceptance evidence.
- Complete engineering issue closure and governance reconciliation.
