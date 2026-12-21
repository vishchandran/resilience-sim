#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../../.."

OPENSSL="${PKI_OPENSSL:-openssl}"

PKI="$PWD/secrets/dev/pki"

IMAGE="${GATEWAY_VALIDATION_IMAGE:-resilience-sim/api-gateway:0.1.0}"

PREFIX="resilience-tls-validation-$$"

NET="${PREFIX}-net"
SERVER="${PREFIX}-server"
GATEWAY="${PREFIX}-gateway"

MATERIAL="$(mktemp -d)"

cleanup() {
    docker rm -f "$SERVER" "$GATEWAY" \
        >/dev/null 2>&1 || true

    docker network rm "$NET" \
        >/dev/null 2>&1 || true

    rm -rf "$MATERIAL"
}

trap cleanup EXIT

umask 077

mkdir -p "$MATERIAL/server"
mkdir -p "$MATERIAL/gateway"
mkdir -p "$MATERIAL/client"

for service in ciam-01 gateway-01 gmt-01 gmt-02
do
    IDENTITY="${service}.ca.dev.resilience.internal"

    INSTANCE="$PKI/instances/$IDENTITY"

    bash scripts/engineering/pki/validate-certificate.sh \
        "$IDENTITY" \
        "$INSTANCE/instance.crt" \
        "$INSTANCE/instance.key"

    cp "$INSTANCE/instance.crt" \
        "$MATERIAL/client/$service.crt"

    cat "$INSTANCE/instance.crt" \
        "$PKI/trust/issuing-ca.crt" \
        > "$MATERIAL/client/$service-chain.crt"

    if [[ "$service" != "gmt-01" ]]; then
        cp "$INSTANCE/instance.key" \
            "$MATERIAL/client/$service.key"
    fi
done

cp "$PKI/instances/gmt-01.ca.dev.resilience.internal/instance.key" \
    "$MATERIAL/server/server.key"

cp "$MATERIAL/client/gmt-01-chain.crt" \
    "$MATERIAL/server/server-chain.crt"

cp "$MATERIAL/client/gateway-01.key" \
    "$MATERIAL/gateway/server.key"

cp "$MATERIAL/client/gateway-01-chain.crt" \
    "$MATERIAL/gateway/server-chain.crt"

for directory in server gateway client
do
    cp "$PKI/trust/root-ca.crt" \
        "$MATERIAL/$directory/root-ca.crt"
done

"$OPENSSL" req \
    -x509 \
    -newkey rsa:2048 \
    -nodes \
    -days 1 \
    -subj "/CN=untrusted-validation" \
    -keyout "$MATERIAL/client/untrusted.key" \
    -out "$MATERIAL/client/untrusted-chain.crt" \
    2>/dev/null

# Temporary container-readable material.
# The parent directory remains protected.
chmod 755 "$MATERIAL/"*/
chmod 644 "$MATERIAL/"*/*

test "$(docker image inspect "$IMAGE" \
    --format '{{.Architecture}}')" = "arm64"

test "$(docker image inspect "$IMAGE" \
    --format '{{.Config.User}}')" = "10001:10001"

docker network create --internal "$NET"

echo "=== Start isolated mutual TLS endpoint ==="

docker run -d \
    --name "$SERVER" \
    --network "$NET" \
    --network-alias gmt-01.ca.dev.resilience.internal \
    --network-alias wrong-gmt.ca.dev.resilience.internal \
    --platform linux/arm64 \
    --memory 32m \
    --memory-swap 32m \
    --cpus 0.25 \
    --read-only \
    --cap-drop ALL \
    --security-opt no-new-privileges \
    --no-healthcheck \
    -v "$MATERIAL/server:/run/tls:ro" \
    -v "$PWD/scripts/engineering/pki/tls-validation-server.py:/tmp/server.py:ro" \
    --entrypoint python \
    "$IMAGE" /tmp/server.py

echo "=== Start gateway with DEV inbound TLS ==="

docker run -d \
    --name "$GATEWAY" \
    --network "$NET" \
    --network-alias gateway-01.ca.dev.resilience.internal \
    --platform linux/arm64 \
    --memory 64m \
    --memory-swap 64m \
    --cpus 0.5 \
    --read-only \
    --cap-drop ALL \
    --security-opt no-new-privileges \
    --no-healthcheck \
    -e GATEWAY_CIAM_ORIGIN=https://ciam-01.ca.dev.resilience.internal:8080 \
    -e GATEWAY_CIAM_CA_FILE=/run/tls/root-ca.crt \
    -v "$MATERIAL/gateway:/run/tls:ro" \
    "$IMAGE" \
    uvicorn application.main:app \
    --host 0.0.0.0 \
    --port 8080 \
    --no-access-log \
    --ssl-keyfile /run/tls/server.key \
    --ssl-certfile /run/tls/server-chain.crt

for attempt in $(seq 1 30)
do
    if docker exec "$GATEWAY" python -c '
import ssl
import http.client

context = ssl.create_default_context(
    cafile="/run/tls/root-ca.crt"
)

connection = http.client.HTTPSConnection(
    "gateway-01.ca.dev.resilience.internal",
    8080,
    context=context,
    timeout=2,
)

connection.request("GET", "/health/live")
assert connection.getresponse().status == 200
connection.close()
' >/dev/null 2>&1
    then
        break
    fi

    if [[ "$attempt" = "30" ]]; then
        echo "FAIL: Gateway HTTPS readiness"
        exit 1
    fi

    sleep 1
done

echo "=== Execute TLS and service identity scenarios ==="

docker run --rm \
    --network "$NET" \
    --platform linux/arm64 \
    --memory 64m \
    --memory-swap 64m \
    --cpus 0.5 \
    --read-only \
    --cap-drop ALL \
    --security-opt no-new-privileges \
    -v "$MATERIAL/client:/run/tls:ro" \
    -v "$PWD/scripts/engineering/pki/test-tls-boundaries.py:/tmp/test.py:ro" \
    --entrypoint python \
    "$IMAGE" /tmp/test.py

echo "=== Verify server-side TLS rejection evidence ==="

SERVER_LOG="$(docker logs "$SERVER" 2>&1)"

printf '%s\n' "$SERVER_LOG"

MISSING_CERT_COUNT="$(printf '%s\n' "$SERVER_LOG" |
    grep -c '^TLS_HANDSHAKE_REJECTED reason=PEER_DID_NOT_RETURN_A_CERTIFICATE$' ||
    true)"

UNTRUSTED_CERT_COUNT="$(printf '%s\n' "$SERVER_LOG" |
    grep -c '^TLS_HANDSHAKE_REJECTED reason=CERTIFICATE_VERIFY_FAILED$' ||
    true)"

test "$MISSING_CERT_COUNT" = "1"
test "$UNTRUSTED_CERT_COUNT" = "1"

echo "PASS MTLS-02: Missing client certificate rejected"
echo "PASS MTLS-03: Untrusted client certificate rejected"
echo "PASS: Server-side TLS rejection evidence verified"
echo "PASS: All 12 TLS and mutual TLS boundary scenarios"

echo "=== Runtime resource snapshot ==="

docker stats --no-stream \
    --format '{{.Name}} {{.MemUsage}} CPU={{.CPUPerc}}' \
    "$SERVER" "$GATEWAY"

for container in "$SERVER" "$GATEWAY"
do
    test "$(docker inspect "$container" \
        --format '{{.State.OOMKilled}}')" = "false"

    test "$(docker inspect "$container" \
        --format '{{.State.Running}}')" = "true"
done

echo "PASS: Runtime resource validation"
