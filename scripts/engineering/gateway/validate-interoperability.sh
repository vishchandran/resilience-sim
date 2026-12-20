#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../../.."

DB_IMAGE="$(node --input-type=module -e '
import fs from "node:fs";
import assert from "node:assert/strict";

const inventory = JSON.parse(
    fs.readFileSync(
        "config/security/remediation-candidates.json",
        "utf8"
    )
);

const candidates = inventory.candidates.filter(
    candidate => candidate.id === "postgresql"
);

assert.equal(candidates.length, 1);
assert.equal(candidates[0].source, "external-image");

const reference = candidates[0].reference;

assert.match(
    reference,
    /^postgres:17-alpine@sha256:[a-f0-9]{64}$/
);

console.log(reference);
')"
APP_IMAGE="${CIAM_VALIDATION_IMAGE:-resilience-sim/ciam:0.1.0}"

PREFIX="resilience-ciam-validation-$$"
DB="${PREFIX}-db"
APP="${PREFIX}-app"
NET="${PREFIX}-net"
VOL="${PREFIX}-data"
GATEWAY="${PREFIX}-gateway"

TLS_MODE="${GATEWAY_VALIDATION_TLS_MODE:-self-signed}"

case "$TLS_MODE" in
    self-signed)
        TLS_HOST="$APP"
        ;;
    dev-ca)
        TLS_HOST="ciam-01.ca.dev.resilience.internal"
        ;;
    *)
        echo "FAIL: Unsupported TLS validation mode"
        exit 1
        ;;
esac
GATEWAY_IMAGE="${GATEWAY_VALIDATION_IMAGE:-resilience-sim/api-gateway:0.1.0}"

SECRET_DIR="$(mktemp -d)"
STATE_DIR="$(mktemp -d)"

cleanup() {
    docker rm -f "$GATEWAY" "$APP" "$DB" >/dev/null 2>&1 || true
    docker network rm "$NET" >/dev/null 2>&1 || true
    docker volume rm "$VOL" >/dev/null 2>&1 || true
    rm -rf "$SECRET_DIR" "$STATE_DIR"
}

trap cleanup EXIT

umask 077

openssl rand -hex 32 > "$SECRET_DIR/admin-password"
openssl rand -hex 32 > "$SECRET_DIR/app-password"
openssl rand -hex 24 > "$SECRET_DIR/validation-password"

openssl genpkey \
    -algorithm RSA \
    -pkeyopt rsa_keygen_bits:2048 \
    -out "$SECRET_DIR/signing.pem" 2>/dev/null

if [[ "$TLS_MODE" == "dev-ca" ]]; then
    PKI="$PWD/secrets/dev/pki"
    INSTANCE="$PKI/instances/$TLS_HOST"

    bash scripts/engineering/pki/validate-certificate.sh \
        "$TLS_HOST" \
        "$INSTANCE/instance.crt" \
        "$INSTANCE/instance.key"

    cp "$INSTANCE/instance.key" \
        "$SECRET_DIR/validation.key"

    cat "$INSTANCE/instance.crt" \
        "$PKI/trust/issuing-ca.crt" \
        > "$SECRET_DIR/server-chain.crt"

    cp "$PKI/trust/root-ca.crt" \
        "$SECRET_DIR/validation.crt"

    echo "PASS: DEV CA trust material prepared"
else
    openssl req -x509 -newkey rsa:2048 -nodes \
        -days 2 \
        -subj "/CN=$APP" \
        -addext "subjectAltName=DNS:$APP" \
        -keyout "$SECRET_DIR/validation.key" \
        -out "$SECRET_DIR/validation.crt" \
        2>/dev/null

    cp "$SECRET_DIR/validation.crt" \
        "$SECRET_DIR/server-chain.crt"
fi

chmod 644 "$SECRET_DIR/"*
chmod 777 "$STATE_DIR"

printf '\n=== CIAM integration validation ===\n'
date -u

if [[ -z "${CIAM_VALIDATION_IMAGE:-}" ]]; then
    bash scripts/engineering/build-service.sh ciam 0.1.0
else
    docker image inspect "$APP_IMAGE" >/dev/null
fi

test "$(docker image inspect "$APP_IMAGE"     --format '{{.Architecture}}')" = "arm64"

test "$(docker image inspect "$APP_IMAGE"     --format '{{.Config.User}}')" = "10001:10001"

docker pull --platform linux/arm64 "$DB_IMAGE"

docker network create --internal "$NET"
docker volume create "$VOL"

docker run -d \
    --name "$DB" \
    --platform linux/arm64 \
    --network "$NET" \
    --memory 96m \
    --memory-swap 96m \
    --cpus 0.25 \
    -e POSTGRES_DB=ciam \
    -e POSTGRES_USER=ciam_admin \
    -e POSTGRES_PASSWORD_FILE=/run/secrets/admin-password \
    -v "$SECRET_DIR/admin-password:/run/secrets/admin-password:ro" \
    -v "$VOL:/var/lib/postgresql/data" \
    "$DB_IMAGE" \
    -c shared_buffers=16MB \
    -c max_connections=10 \
    -c work_mem=1MB \
    -c maintenance_work_mem=8MB

wait_db() {
    for attempt in $(seq 1 60); do
        if docker exec "$DB" pg_isready \
            -h 127.0.0.1 -U ciam_admin -d ciam \
            >/dev/null 2>&1; then
            return 0
        fi
        sleep 1
    done
    echo "FAIL: Database readiness"
    return 1
}

wait_app() {
    for attempt in $(seq 1 60); do
        if docker exec -e CIAM_VALIDATION_TLS_HOST="$TLS_HOST" "$APP" python -c '
import os
import ssl
import http.client

context = ssl.create_default_context(
    cafile="/run/secrets/validation.crt"
)

connection = http.client.HTTPSConnection(
    os.environ["CIAM_VALIDATION_TLS_HOST"],
    8080,
    timeout=2,
    context=context,
)

connection.request("GET", "/health/ready")
assert connection.getresponse().status == 200
connection.close()
' >/dev/null 2>&1; then
            return 0
        fi
        sleep 1
    done
    echo "FAIL: CIAM readiness"
    return 1
}

db() {
    docker exec -i "$DB" \
        psql -X -v ON_ERROR_STOP=1 \
        -U ciam_admin -d ciam "$@"
}

wait_db

db < services/ciam/application/infrastructure/schema.sql

{
    printf "CREATE ROLE ciam_app LOGIN PASSWORD '"
    tr -d '\n' < "$SECRET_DIR/app-password"
    printf "' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;\n"
} | db

db < services/ciam/application/infrastructure/permissions.sql

docker run --rm \
    --platform linux/arm64 \
    --network "$NET" \
    -e PYTHONPATH=/app \
    -e CIAM_DB_HOST="$DB" \
    -e CIAM_ADMIN_USER=ciam_admin \
    -e CIAM_ADMIN_PASSWORD_FILE=/run/secrets/admin-password \
    -e CIAM_VALIDATION_PASSWORD_FILE=/run/secrets/validation-password \
    -v "$SECRET_DIR/admin-password:/run/secrets/admin-password:ro" \
    -v "$SECRET_DIR/validation-password:/run/secrets/validation-password:ro" \
    -v "$PWD/scripts/engineering/ciam/seed-validation.py:/tmp/seed.py:ro" \
    --entrypoint python \
    "$APP_IMAGE" /tmp/seed.py

docker run -d \
    --name "$APP" \
    --platform linux/arm64 \
    --network "$NET" \
    --network-alias "$TLS_HOST" \
    --no-healthcheck \
    --memory 96m \
    --memory-swap 96m \
    --cpus 0.5 \
    -e CIAM_DB_HOST="$DB" \
    -e CIAM_DB_NAME=ciam \
    -e CIAM_DB_USER=ciam_app \
    -e CIAM_DB_PASSWORD_FILE=/run/secrets/app-password \
    -e CIAM_SIGNING_KEY_FILE=/run/secrets/signing.pem \
    -e CIAM_CUSTOMER_ORIGIN=https://customer.test \
    -e CIAM_WORKFORCE_ORIGIN=https://workforce.test \
    -v "$SECRET_DIR/app-password:/run/secrets/app-password:ro" \
    -v "$SECRET_DIR/signing.pem:/run/secrets/signing.pem:ro" \
    -v "$SECRET_DIR/validation.key:/run/secrets/validation.key:ro" \
    -v "$SECRET_DIR/server-chain.crt:/run/secrets/server-chain.crt:ro" \
    -v "$SECRET_DIR/validation.crt:/run/secrets/validation.crt:ro" \
    "$APP_IMAGE" \
    uvicorn application.main:app \
    --host 0.0.0.0 --port 8080 \
    --no-access-log \
    --ssl-keyfile /run/secrets/validation.key \
    --ssl-certfile /run/secrets/server-chain.crt

wait_app


echo "=== Start gateway within approved resource allocation ==="

docker run -d \
    --name "$GATEWAY" \
    --platform linux/arm64 \
    --network "$NET" \
    --memory 64m \
    --memory-swap 64m \
    --cpus 0.5 \
    --read-only \
    --cap-drop ALL \
    --security-opt no-new-privileges \
    -e GATEWAY_CIAM_ORIGIN="https://$TLS_HOST:8080" \
    -e GATEWAY_CIAM_CA_FILE=/run/trust/validation.crt \
    -v "$SECRET_DIR/validation.crt:/run/trust/validation.crt:ro" \
    "$GATEWAY_IMAGE" \
    uvicorn application.main:app \
    --host 0.0.0.0 --port 8080 \
    --no-access-log

wait_gateway() {
    for attempt in $(seq 1 60); do
        if docker exec "$GATEWAY" python -c '
import http.client

connection = http.client.HTTPConnection(
    "127.0.0.1", 8080, timeout=2
)

connection.request("GET", "/health/live")
assert connection.getresponse().status == 200
connection.close()
' >/dev/null 2>&1; then
            return 0
        fi

        sleep 1
    done

    echo "FAIL: Gateway liveness"
    return 1
}

run_gateway_test() {
    docker run --rm \
        --platform linux/arm64 \
        --network "$NET" \
        --memory 128m \
        --cpus 0.5 \
        -e CIAM_HOST="$TLS_HOST" \
        -e GATEWAY_HOST="$GATEWAY" \
        -v "$SECRET_DIR/validation-password:/run/secrets/validation-password:ro" \
        -v "$SECRET_DIR/validation.crt:/run/trust/validation.crt:ro" \
        -v "$STATE_DIR:/state" \
        -v "$PWD/scripts/engineering/gateway/test-interoperability.py:/tmp/test.py:ro" \
        --entrypoint python \
        "$APP_IMAGE" /tmp/test.py "$1"
}

wait_gateway

echo "=== Actual CIAM-issued JWT interoperability ==="

run_gateway_test functional

echo "=== Bounded authenticated workload ==="

run_gateway_test load &
LOAD_PID=$!

while kill -0 "$LOAD_PID" 2>/dev/null; do
    docker stats --no-stream \
        --format '{{.Name}} {{.MemUsage}} CPU={{.CPUPerc}}' \
        "$GATEWAY" "$APP" "$DB"

    sleep 1
done

wait "$LOAD_PID"

test "$(docker inspect "$GATEWAY" \
    --format '{{.State.OOMKilled}}')" = "false"

test "$(docker inspect "$GATEWAY" \
    --format '{{.HostConfig.Memory}}')" = "67108864"

test "$(docker inspect "$GATEWAY" \
    --format '{{.State.Running}}')" = "true"

echo "PASS GW-12: Gateway remained within enforced 64 MiB limit"

echo "=== CIAM outage with existing trusted keys ==="

docker stop "$APP"

run_gateway_test outage

echo "=== Gateway restart during CIAM outage ==="

docker restart "$GATEWAY"

wait_gateway

run_gateway_test cold-start

echo "=== Restore CIAM and gateway authentication ==="

docker start "$APP"

wait_app

sleep 6

run_gateway_test recovery

echo "=== Final runtime resource snapshot ==="

docker stats --no-stream \
    --format '{{.Name}} {{.MemUsage}} CPU={{.CPUPerc}}' \
    "$GATEWAY" "$APP" "$DB"

for container in "$GATEWAY" "$APP" "$DB"; do
    test "$(docker inspect "$container" \
        --format '{{.State.OOMKilled}}')" = "false"

    test "$(docker inspect "$container" \
        --format '{{.State.Running}}')" = "true"
done

echo "=========================================="
echo "PASS: All 12 gateway interoperability scenarios"
echo "PASS: Actual CIAM-issued JWTs"
echo "PASS: HTTPS JWKS retrieval"
echo "PASS: TLS validation mode — $TLS_MODE"
echo "PASS: Customer/workforce isolation"
echo "PASS: Cached authentication during outage"
echo "PASS: Cold-start fail-closed behaviour"
echo "PASS: Authentication recovery"
echo "PASS: Gateway resource validation"
echo "=========================================="
