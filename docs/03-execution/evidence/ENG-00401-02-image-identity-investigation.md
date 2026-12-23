# ENG-00401-02 — External Container Image Identity

## Classification

Resolved engineering investigation.
No image integrity incident was established.

## Observation

Docker and Trivy reported different image identifiers
for the same registered collector image.

## Confirmed explanation

Docker reported the multi-platform registry index digest.

Trivy reported the platform-specific configuration digest.

The registry index and ARM64 manifest were retrieved and
their SHA-256 identifiers independently verified.

The ARM64 manifest configuration digest matched the
scanner-reported identity exactly.

## Implemented controls

- Immutable external image inventory.
- ARM64 platform enforcement.
- Registry manifest byte-integrity verification.
- Configuration-to-scanner identity verification.
- Fail-closed monitoring classification.
- Evidence checksums and separate monitoring records.

## Validation

| Control | Result |
|---|---:|
| Inventory and Compose regression | 19/19 |
| Image identity regression | 12/12 |
| Scanner outcome regression | 8/8 |
| Complete security regression | 330/330 |

## Limitations

Registry availability is required for identity verification.

Hosted execution of the updated monitoring workflow
remains pending.

Local evidence was generated from uncommitted development
changes and is not equivalent to source-bound hosted evidence.

## Evidence

- [Identity investigation](WBS-004.01/05-continuous-monitoring/image-identity-verification.txt)
- [Automated identity control](WBS-004.01/05-continuous-monitoring/automated-identity.txt)
- [Scanner outcomes](WBS-004.01/05-continuous-monitoring/scanner-outcomes.txt)
