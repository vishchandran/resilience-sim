#!/bin/bash
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
TARGET="$REPO/infra/build/self-managed/prometheus"

ARCHIVE="${1:?Provide qualified corrected-rootfs.tar}"
TAG="resilience-sim/prometheus:sec004-assembly-replay-local"
REFERENCE="resilience-sim/prometheus:3.17.0-sec004.1-clean-local"

(
    cd "$TARGET"
    shasum -a 256 -c BUILD-INPUTS.sha256
)

EXPECTED=$(awk '{print $1}' "$TARGET/rootfs.sha256")
ACTUAL=$(shasum -a 256 "$ARCHIVE" | awk '{print $1}')

test "$EXPECTED" = "$ACTUAL"

echo "Qualified filesystem checksum: PASS"

test "$(docker image inspect "$REFERENCE" \
    --format '{{.Id}}')" = \
    "sha256:ce1f6d855394241cff895ed617db346ce139f6ac337af9be6fcf4af396bc7c7e"

if docker image inspect "$TAG" >/dev/null 2>&1; then
    echo "Replay tag already exists; refusing overwrite"
    exit 1
fi


docker import \
    --platform linux/arm64 \
    --change 'USER nobody' \
    --change 'WORKDIR /prometheus' \
    --change 'EXPOSE 9090/tcp' \
    --change 'VOLUME ["/prometheus"]' \
    --change 'ENTRYPOINT ["/bin/prometheus"]' \
    --change 'CMD ["--config.file=/etc/prometheus/prometheus.yml","--storage.tsdb.path=/prometheus"]' \
    --change 'ENV PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin' \
    --change 'LABEL maintainer="The Prometheus Authors <prometheus-developers@googlegroups.com>"' \
    --change 'LABEL org.opencontainers.image.authors="The Prometheus Authors"' \
    --change 'LABEL org.opencontainers.image.vendor="Prometheus"' \
    --change 'LABEL org.opencontainers.image.title="Prometheus"' \
    --change 'LABEL org.opencontainers.image.description="The Prometheus monitoring system and time series database"' \
    --change 'LABEL org.opencontainers.image.source="https://github.com/prometheus/prometheus"' \
    --change 'LABEL org.opencontainers.image.url="https://github.com/prometheus/prometheus"' \
    --change 'LABEL org.opencontainers.image.documentation="https://prometheus.io/docs"' \
    --change 'LABEL org.opencontainers.image.licenses="Apache License 2.0"' \
    --change 'LABEL io.prometheus.image.variant="busybox"' \
    --change 'LABEL org.opencontainers.image.version="3.17.0-sec004.1"' \
    --change 'LABEL io.resilience-sim.remediation="SEC-004"' \
    "$ARCHIVE" "$TAG"

echo "=== VERIFY REPLAY IMAGE ==="

node - "$REFERENCE" "$TAG" <<'NODE'
const {execFileSync} = require("child_process");

const [reference, replay] = process.argv.slice(2);

function inspect(image) {
    return JSON.parse(execFileSync(
        "docker", ["image", "inspect", image],
        {encoding: "utf8"}
    ))[0];
}

const a = inspect(reference);
const b = inspect(replay);

if (b.Architecture !== "arm64" || b.Os !== "linux")
    throw new Error("Platform mismatch");

if (JSON.stringify(a.RootFS.Layers) !==
    JSON.stringify(b.RootFS.Layers))
    throw new Error("Filesystem layer mismatch");

const keys = [
    "User", "Env", "Entrypoint", "Cmd",
    "Volumes", "WorkingDir", "ExposedPorts",
    "Labels", "Healthcheck", "StopSignal",
    "Shell", "OnBuild"
];

for (const key of keys) {
    if (JSON.stringify(a.Config[key]) !==
        JSON.stringify(b.Config[key]))
        throw new Error("Runtime mismatch: " + key);

    console.log(key + ": PASS");
}

console.log("Runtime controls:", keys.length + "/" + keys.length);
console.log("Filesystem DiffID:", b.RootFS.Layers[0]);
console.log("Reference image:", a.Id);
console.log("Replay image:", b.Id);
console.log("Reusable image import: PASS");
console.log("Publication / deployment: NONE");
NODE
