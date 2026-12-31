#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-}"
SOURCE="${2:-}"
OUTPUT="${3:-}"
CACHE="${4:-}"

if [[ "$MODE" != "verify" && "$MODE" != "build" ]]; then
    echo "Usage: $0 verify|build SOURCE OUTPUT [CACHE]"
    exit 2
fi

[[ -d "$SOURCE" && -d "$OUTPUT" ]]

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
CONTRACT="$REPO/infra/build/self-managed/tempo"
LOCK="$CONTRACT/build-lock.json"

SOURCE="$(cd "$SOURCE" && pwd)"
OUTPUT="$(cd "$OUTPUT" && pwd)"

(
    cd "$CONTRACT"
    shasum -a 256 -c BUILD-INPUTS.sha256
)

echo "=== VERIFY PREPARED SOURCE MANIFESTS ==="

node - "$LOCK" "$SOURCE" <<'NODE'
const fs = require("node:fs");
const crypto = require("node:crypto");
const path = require("node:path");

const [lockFile, source] = process.argv.slice(2);
const lock = JSON.parse(fs.readFileSync(lockFile, "utf8"));

for (const [file, expected] of [
    ["go.mod", lock.sourceInputs.goModSHA256],
    ["go.sum", lock.sourceInputs.goSumSHA256],
    ["vendor/modules.txt", lock.sourceInputs.vendorManifestSHA256]
]) {
    const actual = crypto.createHash("sha256")
        .update(fs.readFileSync(path.join(source, file)))
        .digest("hex");

    if (actual !== expected) {
        throw new Error("Source manifest mismatch: " + file);
    }

    console.log(file + ": PASS");
}
NODE

if [[ "$MODE" == "build" ]]; then

    [[ -n "$CACHE" && -d "$CACHE" ]]
    CACHE="$(cd "$CACHE" && pwd)"

    BUILDER=$(node -p \
        'JSON.parse(require("fs").readFileSync(process.argv[1])).builder.image' \
        "$LOCK")

    LDFLAGS=$(cat "$CONTRACT/linker-flags.txt")

    echo "=== OFFLINE ARM64 COMPILATION ==="

    docker image inspect "$BUILDER" >/dev/null

    docker run --rm \
        --pull never \
        --platform linux/arm64 \
        --network none \
        --cap-drop ALL \
        --security-opt no-new-privileges \
        --memory 4096m \
        --memory-swap 4096m \
        --cpus 2 \
        -e CGO_ENABLED=0 \
        -e GOOS=linux \
        -e GOARCH=arm64 \
        -e GOARM64=v8.0 \
        -e GOCACHE=/cache \
        -e GOTOOLCHAIN=local \
        -e GOPROXY=off \
        -e GOSUMDB=off \
        -e "LDFLAGS=$LDFLAGS" \
        -v "$SOURCE:/source:ro" \
        -v "$OUTPUT:/output:rw" \
        -v "$CACHE:/cache:rw" \
        -w /source \
        "$BUILDER" \
        sh -ec '
            go list -mod=vendor -deps ./cmd/tempo \
                > /output/dependency-graph.txt

            go build -mod=vendor -p 2 \
                -trimpath -buildvcs=false \
                -ldflags "$LDFLAGS" \
                -o /output/tempo ./cmd/tempo

            go version -m /output/tempo \
                > /output/build-metadata.txt

            /output/tempo -version \
                > /output/version.txt 2>&1
        '
fi

echo "=== VERIFY REFERENCE BINARY ==="

EXPECTED=$(node -p \
    'JSON.parse(require("fs").readFileSync(process.argv[1])).referenceArtifact.binarySHA256' \
    "$LOCK")

ACTUAL=$(shasum -a 256 "$OUTPUT/tempo" | awk '{print $1}')

echo "Expected: $EXPECTED"
echo "Actual:   $ACTUAL"

[[ "$EXPECTED" == "$ACTUAL" ]]

file "$OUTPUT/tempo"

grep -q 'GOARCH=arm64' "$OUTPUT/build-metadata.txt"
grep -q 'GOOS=linux' "$OUTPUT/build-metadata.txt"
grep -q 'CGO_ENABLED=0' "$OUTPUT/build-metadata.txt"
grep -q '3.1.2-sec004.2' "$OUTPUT/version.txt"

echo "Reference binary integrity: PASS"
echo "Execution mode: $MODE"
echo "Publication: NOT PERFORMED"
echo "Deployment: NOT PERFORMED"
