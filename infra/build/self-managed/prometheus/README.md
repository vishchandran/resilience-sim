# SEC-004 — Self-managed Prometheus

Local ARM64 remediation of Prometheus 3.17.0.

The reference artifact uses a pinned upstream source revision,
Go 1.27.5, targeted dependency patches and verified upstream
frontend release assets.

## Build

Run the repository build executor in verify mode to check
retained inputs.

Compile mode requires a separately prepared workspace containing
the pinned and patched source, generated frontend assets,
verified module cache, writable build cache and empty output
directory.

Compilation is offline. Reference binary checksums are enforced.

## Assembly

The retained assembly script accepts an assembly directory
containing original-rootfs.tar and a directory containing the
qualified replacement binaries.

It replaces only bin/prometheus and bin/promtool.

The assembly output was replayed against the qualified reference.
The reusable importer verifies the qualified rootfs checksum,
imports a local replay image and verifies filesystem and runtime
parity against the qualified reference.
Neither executor publishes or deploys an image.

## Licensing and distribution

Upstream Apache 2.0 LICENSE and NOTICE are retained.
The validated CycloneDX SBOM contains 447 components but no
component-level license metadata.

Dependency and frontend distribution obligations remain open.
No legal clearance or image distribution authorization is implied.

## Qualification boundary

Local security and component functional qualification passed.
Independent compilation replay, clean-room build preparation,
integrated regression, hosted signing and release acceptance remain
outstanding.
