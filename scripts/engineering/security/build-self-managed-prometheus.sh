#!/bin/bash
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
TARGET="$REPO/infra/build/self-managed/prometheus"

MODE="${1:-verify}"
WORK="${2:-$HOME/.resilience-sim/workspaces/sec004-prometheus}"

BUILDER="docker.io/library/golang@sha256:18472be64fa41bf765d64a23f6e4098f52cc60f10bfb9e17fd217a08010a58ae"

GIT=(/usr/bin/arch -arm64 /usr/bin/git)

(
    cd "$TARGET"
    shasum -a 256 -c BUILD-INPUTS.sha256
)

case "$MODE" in
    verify)
        echo "Retained build inputs: PASS"
        exit 0
        ;;
    compile)
        ;;
    *)
        echo "Usage: $0 verify|compile [prepared-workspace]"
        exit 2
        ;;
esac

cd "$WORK/source"

test "$("${GIT[@]}" rev-parse HEAD)" = \
    "09044a3c117f4690a75518ae0ef591a9c7181939"

"${GIT[@]}" diff --binary HEAD -- go.mod go.sum |
    cmp - "$TARGET/patches/dependency-remediation.patch"

test -s web/ui/embed.go

printf '%s  %s\n' \
    "7ccce00ce1179e1b9efb28c82b63b6bed11b6503be9a371cb364f6be9cb84d01" \
    "$WORK/prometheus-web-ui-3.17.0.tar.gz" |
    shasum -a 256 -c -


echo "=== VERIFY TRACKED SOURCE BOUNDARY ==="

"${GIT[@]}" diff --name-only

test "$("${GIT[@]}" diff --name-only)" = \
    "$(printf 'go.mod\ngo.sum')"

echo "=== OFFLINE ARM64 COMPILATION ==="

mkdir -p "$WORK/build-output"

test ! -e "$WORK/build-output/prometheus"
test ! -e "$WORK/build-output/promtool"

BUILD_DATE=$(cat "$TARGET/build-date.txt")

START=$(date +%s)

docker run --rm \
    --pull never \
    --platform linux/arm64 \
    --network none \
    --memory 4g \
    --memory-swap 4g \
    --cpus 2 \
    --cap-drop ALL \
    --security-opt no-new-privileges \
    --user "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -e GOTOOLCHAIN=local \
    -e GOOS=linux \
    -e GOARCH=arm64 \
    -e CGO_ENABLED=0 \
    -e GOMAXPROCS=2 \
    -e GOMEMLIMIT=3000MiB \
    -e GOPROXY=off \
    -e GOSUMDB=off \
    -e GOMODCACHE=/modules \
    -e GOCACHE=/cache \
    -e BUILD_DATE="$BUILD_DATE" \
    -v "$WORK/source:/src:ro" \
    -v "$WORK/go-mod-cache:/modules:ro" \
    -v "$WORK/go-build-cache:/cache" \
    -v "$WORK/build-output:/output" \
    -w /src \
    "$BUILDER" \
    /bin/sh -ec '
        go version

        LDFLAGS="-X github.com/prometheus/common/version.Version=3.17.0-sec004.1"
        LDFLAGS="$LDFLAGS -X github.com/prometheus/common/version.Revision=09044a3c117f4690a75518ae0ef591a9c7181939"
        LDFLAGS="$LDFLAGS -X github.com/prometheus/common/version.Branch=sec004-self-managed"
        LDFLAGS="$LDFLAGS -X github.com/prometheus/common/version.BuildUser=sec004"
        LDFLAGS="$LDFLAGS -X github.com/prometheus/common/version.BuildDate=$BUILD_DATE"
        LDFLAGS="$LDFLAGS -extldflags -static"

        echo "Validating embedded assets and dependency graph"

        go list -mod=readonly \
            -tags netgo,builtinassets \
            -deps ./cmd/prometheus ./cmd/promtool \
            >/output/dependency-graph.txt

        for binary in prometheus promtool; do
            echo "Compiling $binary"
            date -u

            go build \
                -mod=readonly \
                -p 2 \
                -trimpath \
                -buildvcs=false \
                -tags netgo,builtinassets \
                -ldflags "$LDFLAGS" \
                -o "/output/$binary" \
                "./cmd/$binary"

            echo "$binary compilation: PASS"
            ls -lh "/output/$binary"
            "/output/$binary" --version
        done

        go version -m \
            /output/prometheus \
            /output/promtool \
            >/output/build-metadata.txt
    '

END=$(date +%s)

echo "Compilation duration: $((END-START)) seconds"

echo "=== VALIDATE COMPILED BINARIES ==="

node - "$WORK" <<'NODE'
const fs = require("fs");
const path = require("path");

const metadata = fs.readFileSync(
    path.join(process.argv[2], "build-output/build-metadata.txt"),
    "utf8"
);

for (const binary of ["prometheus", "promtool"]) {
    const sections = metadata.split(/(?=^\/output\/)/m);
    const block = sections.find(s =>
        s.startsWith("/output/" + binary + ":")
    );

    if (!block)
        throw new Error("Missing binary metadata");

    const required = [
        /go1\.27\.5/,
        /golang\.org\/x\/net\s+v0\.64\.0\s/,
        /golang\.org\/x\/crypto\s+v0\.60\.0\s/,
        /GOARCH=arm64/,
        /GOOS=linux/,
        /CGO_ENABLED=0/,
        /-tags=netgo,builtinassets/
    ];

    if (required.some(r => !r.test(block)))
        throw new Error("Build metadata mismatch: " + binary);

    console.log(binary + ": 7/7 metadata controls PASS");
}
NODE


(
    cd "$WORK/build-output"
    shasum -a 256 -c "$TARGET/compiled-binaries.sha256"
)

echo "Reference binary checksum replay: PASS"
echo "Publication / deployment: NONE"
