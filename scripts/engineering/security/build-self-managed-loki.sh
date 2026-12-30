#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
INPUT="$ROOT/infra/build/self-managed/loki"
MODE="${1:-verify}"

git_arm() {
    /usr/bin/arch -arm64 /usr/bin/git "$@"
}

case "$MODE" in
    verify|compile|package) ;;
    *)
        echo "Unsupported mode: $MODE" >&2
        exit 2
        ;;
esac

lock_value() {
    node --input-type=module -e '
        import fs from "node:fs";
        const lock = JSON.parse(fs.readFileSync(process.argv[1]));
        const value = process.argv[2].split(".")
            .reduce((object, key) => object[key], lock);
        if (typeof value !== "string") process.exit(1);
        console.log(value);
    ' "$INPUT/build-lock.json" "$1"
}

echo "=== VERIFY PINNED BUILD INPUTS ==="

node --input-type=module - "$INPUT" <<'JS'
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import assert from "node:assert/strict";

const root = process.argv[2];
const lock = JSON.parse(
    fs.readFileSync(path.join(root, "build-lock.json"))
);

assert.equal(lock.component, "loki");
assert.equal(lock.platform, "linux/arm64");

for (const entry of lock.retained_inputs) {
    const file = path.resolve(root, entry.path);
    assert.ok(file.startsWith(root + path.sep));
    const digest = "sha256:" + crypto
        .createHash("sha256")
        .update(fs.readFileSync(file))
        .digest("hex");

    assert.equal(digest, entry.sha256);
    console.log("PASS:", entry.path);
}

for (const ref of [
    lock.builder.reference,
    lock.official_runtime_donor,
    lock.runtime_base
]) {
    assert.match(ref, /@sha256:[a-f0-9]{64}$/);
}

assert.equal(lock.qualification.publication_authorized, false);
assert.equal(lock.qualification.deployment_authorized, false);

console.log("PASS: Pinned references and authorization boundary");
JS

if [ "$MODE" = "verify" ]; then
    echo "Build input verification: PASS"
    exit 0
fi

WORK="${2:?Provide a dedicated build workspace}"
test -d "$WORK"
WORK="$(cd "$WORK" && pwd -P)"

case "$WORK/" in
    "$ROOT/"*) echo "Workspace must be outside repository"; exit 1 ;;
esac

SOURCE="$WORK/source"
BUILD="$WORK/build"
CTX="$WORK/context"

COMMIT="$(lock_value source_commit)"
BUILDER="$(lock_value builder.reference)"
VERSION="$(lock_value self_managed_version)"
EXPECTED="$(lock_value reference_artifact.binary_sha256)"
BUILD_DATE="$(cat "$INPUT/build-date.txt")"

verify_binary() {
    test -f "$BUILD/loki"

    ACTUAL="sha256:$(shasum -a 256 "$BUILD/loki" | awk '{print $1}')"

    test "$ACTUAL" = "$EXPECTED"

    echo "PASS: Reference binary checksum"
}

if [ "$MODE" = "compile" ]; then

    echo "=== PREPARE PINNED SOURCE ==="

    test -d "$SOURCE/.git"
    test "$(git_arm -C "$SOURCE" rev-parse HEAD)" = "$COMMIT"
    test -z "$(git_arm -C "$SOURCE" status --porcelain)"

    git_arm -C "$SOURCE" apply --check \
        "$INPUT/patches/dependency-remediation.patch"

    git_arm -C "$SOURCE" apply \
        "$INPUT/patches/dependency-remediation.patch"

    mkdir -p "$BUILD" "$WORK/tmp" "$WORK/cache" "$WORK/modules"

    echo "=== REGENERATE VENDOR TREE ==="

    docker run --rm \
        --platform linux/arm64 \
        --memory 1024m \
        --memory-swap 1024m \
        --cpus 1 \
        --cap-drop ALL \
        --security-opt no-new-privileges \
        -v "$SOURCE:/src" \
        -v "$WORK/cache:/go-cache" \
        -v "$WORK/modules:/go-mod-cache" \
        -w /src \
        -e GOTOOLCHAIN=local \
        -e GOWORK=off \
        -e GOFLAGS= \
        -e GOCACHE=/go-cache \
        -e GOMODCACHE=/go-mod-cache \
        -e GOPROXY=https://proxy.golang.org \
        -e GOSUMDB=sum.golang.org \
        -e GOPRIVATE= \
        -e GONOSUMDB= \
        -e GONOPROXY= \
        "$BUILDER" /bin/bash -euc '
            go mod download
            go mod verify
            go mod vendor
            go list -mod=vendor -m \
                golang.org/x/net golang.org/x/crypto
        '

    git_arm -C "$SOURCE" diff --binary \
        > "$BUILD/reconstructed-backport.patch"

    cmp "$INPUT/patches/dependency-remediation.patch" \
        "$BUILD/reconstructed-backport.patch"

    test -z "$(git_arm -C "$SOURCE" ls-files --others --exclude-standard)"

    echo "PASS: Exact remediation patch reconstructed"

    echo "=== OFFLINE ARM64 COMPILATION ==="

    docker run --rm \
        --platform linux/arm64 \
        --network none \
        --memory 1024m \
        --memory-swap 1024m \
        --cpus 1 \
        --cap-drop ALL \
        --security-opt no-new-privileges \
        --read-only \
        -v "$WORK/tmp:/tmp:rw" \
        -v "$SOURCE:/src:ro" \
        -v "$BUILD:/output" \
        -v "$WORK/cache:/go-cache" \
        -v "$WORK/modules:/go-mod-cache:ro" \
        -w /src \
        -e GOTOOLCHAIN=local \
        -e GOWORK=off \
        -e GOCACHE=/go-cache \
        -e GOMODCACHE=/go-mod-cache \
        -e GOPROXY=off \
        -e GOOS=linux \
        -e GOARCH=arm64 \
        -e CGO_ENABLED=0 \
        -e GOMAXPROCS=1 \
        -e GOMEMLIMIT=700MiB \
        -e RELEASE_VERSION="$VERSION" \
        -e RELEASE_REVISION="$COMMIT" \
        -e RELEASE_BUILD_DATE="$BUILD_DATE" \
        "$BUILDER" /bin/bash -euc '
            PKG=github.com/grafana/loki/v3/pkg/util/build

            FLAGS="-extldflags -static -s -w"
            FLAGS="$FLAGS -X ${PKG}.Version=${RELEASE_VERSION}"
            FLAGS="$FLAGS -X ${PKG}.Revision=${RELEASE_REVISION}"
            FLAGS="$FLAGS -X ${PKG}.Branch=sec004-self-managed"
            FLAGS="$FLAGS -X ${PKG}.BuildUser=resilience-sim-sec004"
            FLAGS="$FLAGS -X ${PKG}.BuildDate=${RELEASE_BUILD_DATE}"

            go build \
                -p 1 \
                -mod=vendor \
                -tags=netgo \
                -trimpath \
                -buildvcs=false \
                -ldflags="$FLAGS" \
                -o /output/loki \
                ./cmd/loki

            go version -m /output/loki \
                > /output/loki-build-metadata.txt

            /output/loki -version \
                > /output/loki-version.txt 2>&1
        '

    verify_binary

    echo "Compilation and reference binary comparison: PASS"
    exit 0
fi

echo "=== PACKAGE VERIFIED BINARY ==="

verify_binary

mkdir -p "$CTX"

cp "$INPUT/Dockerfile" "$CTX/Dockerfile"
cp "$INPUT/.dockerignore" "$CTX/.dockerignore"
cp "$BUILD/loki" "$CTX/loki"
chmod 755 "$CTX/loki"

TARGET="resilience-sim/loki:${VERSION}-rebuild-local"

docker buildx build \
    --platform linux/arm64 \
    --network none \
    --progress plain \
    --provenance=false \
    --sbom=false \
    --metadata-file "$BUILD/image-build-metadata.json" \
    --load \
    --tag "$TARGET" \
    "$CTX"

docker image inspect "$TARGET" > "$BUILD/image-inspect.json"

echo "Local candidate: $TARGET"
echo "Security and runtime qualification required for rebuilt image"
echo "Publication / deployment: NONE"
