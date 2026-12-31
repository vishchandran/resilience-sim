# Tempo self-managed remediation

## Purpose

SEC-004 controlled third-party image remediation for Tempo 3.1.2.
The official upstream image remains the preferred distribution path.

The qualified local candidate is:

`resilience-sim/tempo:3.1.2-sec004.2-clean-local`

This implementation does not authorize publication, deployment,
production signing or automatic image substitution.

## Remediation

- Pinned upstream source and Go 1.27.5 ARM64 builder.
- Updated Go networking and cryptography dependencies.
- Coordinated OpenTelemetry dependency alignment.
- Receiver API compatibility corrections.
- Authenticated Debian tzdata package replacement.
- Preservation of the official runtime configuration.

See `build-lock.json` for exact versions, digests and qualification
boundaries.

## Reusable execution

The compilation executor supports verification of the retained
reference binary and offline compilation from prepared source.

```bash
scripts/engineering/security/build-self-managed-tempo.sh \
    verify SOURCE OUTPUT

scripts/engineering/security/build-self-managed-tempo.sh \
    build SOURCE OUTPUT CACHE
```

Source preparation requires the pinned upstream revision, application
of the retained patch, authenticated dependency acquisition and
vendor regeneration matching the locked manifests.

The assembly executor consumes the verified binary, official donor
filesystem and prepared Debian package inputs.

```bash
scripts/engineering/security/import-self-managed-tempo.sh \
    assemble INPUT DONOR BINARY OUTPUT
```

Import replay uses the same inputs and a temporary local replay tag.

```bash
scripts/engineering/security/import-self-managed-tempo.sh \
    replay INPUT DONOR BINARY OUTPUT \
    resilience-sim/tempo:qualification-replay-local
```

Replay requires the qualified reference image to remain available.
The caller is responsible for removing the temporary replay image.

## Qualification results

| Control | Result |
|---|---|
| Original vulnerability findings cleared | 13/13 |
| Retained final vulnerability findings | 0 |
| Native trace functional qualification | PASS |
| Comparative receiver qualification | PASS |
| SBOM schema validation | PASS |
| SBOM dependency reconciliation | PASS |
| Compilation verification mode | PASS |
| Byte-identical filesystem assembly replay | PASS |
| Image import and runtime equivalence | PASS |
| Independent compilation replay | Not established |
| Integrated platform qualification | Pending |
| Hosted signing and provenance | Pending |

The approved runtime allocation remains 256 MiB.

The build executor validates source manifests but does not independently
authenticate every file in the prepared vendor tree. Its fresh build
mode has not been independently replay-qualified.

Assembly and import replay establish filesystem content and runtime
configuration equivalence. Complete extended filesystem metadata
equivalence has not been established.

## Distribution and licensing

Tempo upstream is licensed under GNU AGPL version 3.

The upstream license and source remediation patch are retained.
Component-level license evidence, complete corresponding source,
third-party notices and distribution obligations require final review.

License evidence availability does not establish legal clearance.

Distribution, publication and deployment remain unauthorized.
