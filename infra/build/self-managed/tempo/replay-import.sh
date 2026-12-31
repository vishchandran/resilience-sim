#!/usr/bin/env bash
set -euo pipefail

CONTRACT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="${1:?Assembly directory required}"
TAG="${2:?Local replay tag required}"
REFERENCE="${3:?Qualified reference image required}"
PYTHON="${SEC004_PYTHON:-python3}"

[[ "$TAG" == resilience-sim/tempo:*replay-local ]]

if docker image inspect "$TAG" >/dev/null 2>&1; then
    echo "HOLD: Replay tag already exists."
    exit 21
fi

EXPECTED=$(node -p \
    'JSON.parse(require("fs").readFileSync(process.argv[1])).referenceArtifact.filesystemDiffID' \
    "$CONTRACT/build-lock.json")

ACTUAL="sha256:$(shasum -a 256 \
    "$BASE/corrected-rootfs.tar" | awk '{print $1}')"

[[ "$EXPECTED" == "$ACTUAL" ]]

"$PYTHON" "$CONTRACT/import.py" "$BASE" "$TAG" prepare

ARGS=()

while IFS= read -r -d '' ARG; do
    case "$ARG" in
        import|docker|"$TAG"|"$BASE/corrected-rootfs.tar")
            ;;
        *)
            ARGS+=("$ARG")
            ;;
    esac
done < "$BASE/import-arguments.bin"

echo "=== IMPORT REPLAY IMAGE ==="

docker import "${ARGS[@]}" \
    "$BASE/corrected-rootfs.tar" "$TAG"

docker image inspect "$TAG" \
    > "$BASE/candidate-inspect-raw.json"

docker image inspect "$REFERENCE" \
    > "$BASE/reference-inspect.json"

echo "=== RUNTIME AND FILESYSTEM EQUIVALENCE ==="

node - "$BASE" "$EXPECTED" "$CONTRACT/build-lock.json" <<'NODE'
const fs = require("node:fs");
const path = require("node:path");

const [base, expected, lockFile] = process.argv.slice(2);

function read(file) {
    return JSON.parse(fs.readFileSync(path.join(base, file)));
}

const candidate = read("candidate-inspect-raw.json")[0];
const reference = read("reference-inspect.json")[0];
const lock = JSON.parse(fs.readFileSync(lockFile));

if (reference.Id !== lock.referenceArtifact.manifestDigest) {
    throw new Error("Qualified reference image identity changed");
}

const fields = [
    "User", "WorkingDir", "Entrypoint", "Cmd",
    "Env", "ExposedPorts", "Volumes", "StopSignal",
    "Healthcheck", "OnBuild", "Shell", "Labels"
];

function canonical(value) {
    if (Array.isArray(value)) return value.map(canonical);
    if (value && typeof value === "object") {
        return Object.fromEntries(
            Object.keys(value).sort()
                .map(k => [k, canonical(value[k])])
        );
    }
    return value ?? null;
}

const results = fields.map(field => ({
    field,
    match: JSON.stringify(canonical(candidate.Config[field]))
        === JSON.stringify(canonical(reference.Config[field]))
}));

const filesystemMatch =
    candidate.RootFS.Layers.length === 1 &&
    candidate.RootFS.Layers[0] === expected &&
    reference.RootFS.Layers.length === 1 &&
    reference.RootFS.Layers[0] === expected;

const platformMatch =
    candidate.Architecture === "arm64" &&
    candidate.Os === "linux";

const passed =
    filesystemMatch && platformMatch &&
    results.every(r => r.match);

const report = {
    result: passed ? "PASS" : "FAIL",
    referenceImageID: reference.Id,
    replayImageID: candidate.Id,
    filesystemMatch,
    platformMatch,
    runtimeConfiguration: results,
    publicationAuthorized: false,
    deploymentAuthorized: false
};

fs.writeFileSync(
    path.join(base, "import-replay-reconciliation.json"),
    JSON.stringify(report, null, 2) + "\n"
);

for (const r of results) {
    console.log(r.field + ": " + (r.match ? "PASS" : "FAIL"));
}

console.log("Filesystem DiffID:", filesystemMatch ? "PASS" : "FAIL");
console.log("Platform:", platformMatch ? "PASS" : "FAIL");
console.log("Import replay:", report.result);

if (!passed) process.exit(1);
NODE
