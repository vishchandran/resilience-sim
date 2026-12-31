#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-}"
INPUT="${2:-}"
DONOR="${3:-}"
BINARY="${4:-}"
OUTPUT="${5:-}"
TAG="${6:-}"

[[ "$MODE" == "assemble" || "$MODE" == "replay" ]]
[[ -d "$INPUT" && -f "$DONOR" && -f "$BINARY" ]]
[[ -d "$OUTPUT" ]]

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
CONTRACT="$REPO/infra/build/self-managed/tempo"
LOCK="$CONTRACT/build-lock.json"
PYTHON="${SEC004_PYTHON:-python3}"

(
    cd "$CONTRACT"
    shasum -a 256 -c BUILD-INPUTS.sha256
)

echo "=== VERIFY PINNED ASSEMBLY INPUTS ==="

node - "$LOCK" "$INPUT" "$DONOR" "$BINARY" <<'NODE'
const fs = require("node:fs");
const crypto = require("node:crypto");
const path = require("node:path");

const [lockFile, input, donor, binary] = process.argv.slice(2);
const lock = JSON.parse(fs.readFileSync(lockFile, "utf8"));
const a = lock.assemblyInputs;

for (const [file, expected] of [
    [donor, a.donorRootfsSHA256],
    [binary, lock.referenceArtifact.binarySHA256],
    [path.join(input, "tzdata-payload.tar"), a.packagePayloadSHA256],
    [path.join(input, "tzdata-control.tar"), a.packageControlSHA256],
    [path.join(input, "tzdata-new-control.txt"), a.packageNewControlSHA256],
    [path.join(input, "tzdata-original-status.txt"), a.packageOriginalStatusSHA256],
    [path.join(input, "official-inspect.json"), a.donorInspectSHA256]
]) {
    const actual = crypto.createHash("sha256")
        .update(fs.readFileSync(file)).digest("hex");

    if (actual !== expected) {
        throw new Error("Assembly input mismatch: " + file);
    }

    console.log(path.basename(file) + ": PASS");
}
NODE

for FILE in \
    tzdata-payload.tar \
    tzdata-control.tar \
    tzdata-new-control.txt \
    tzdata-original-status.txt \
    official-inspect.json
do
    cp "$INPUT/$FILE" "$OUTPUT/$FILE"
done

"$PYTHON" "$CONTRACT/assemble.py" \
    "$OUTPUT" "$DONOR" "$BINARY"

EXPECTED=$(node -p \
    'JSON.parse(require("fs").readFileSync(process.argv[1])).referenceArtifact.filesystemDiffID' \
    "$LOCK")

ACTUAL="sha256:$(shasum -a 256 \
    "$OUTPUT/corrected-rootfs.tar" | awk '{print $1}')"

[[ "$EXPECTED" == "$ACTUAL" ]]

echo "Exact filesystem assembly: PASS"

if [[ "$MODE" == "replay" ]]; then
    [[ "$TAG" == resilience-sim/tempo:*replay-local ]]

    if docker image inspect "$TAG" >/dev/null 2>&1; then
        echo "HOLD: Replay image tag already exists."
        exit 21
    fi

    SEC004_PYTHON="$PYTHON" \
        /bin/bash "$CONTRACT/replay-import.sh" \
        "$OUTPUT" "$TAG" \
        "resilience-sim/tempo:3.1.2-sec004.2-clean-local"
fi

echo "Assembly executor: PASS"
echo "Publication: NOT PERFORMED"
echo "Deployment: NOT PERFORMED"
