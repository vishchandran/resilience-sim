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

SECRET_DIR="$(mktemp -d)"
STATE_DIR="$(mktemp -d)"

cleanup() {
    docker rm -f "$APP" "$DB" >/dev/null 2>&1 || true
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
        if docker exec "$APP" python -c '
import urllib.request
urllib.request.urlopen(
    "http://127.0.0.1:8080/health/ready",
    timeout=2
)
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
    "$APP_IMAGE"

wait_app

run_test() {
    docker run --rm \
        --platform linux/arm64 \
        --network "$NET" \
        -e CIAM_HOST="$APP" \
        -v "$SECRET_DIR/validation-password:/run/secrets/validation-password:ro" \
        -v "$STATE_DIR:/state" \
        -v "$PWD/scripts/engineering/ciam/test-integration.py:/tmp/test.py:ro" \
        --entrypoint python \
        "$APP_IMAGE" /tmp/test.py "$1"
}

printf '\n=== Functional and concurrent authentication ===\n'

run_test functional

printf '\n=== Application restart ===\n'

run_test prepare-restart
docker restart "$APP"
wait_app
run_test after-restart

printf '\n=== Database outage and recovery ===\n'

docker stop "$DB"
run_test outage
docker start "$DB"
wait_db
wait_app

echo "PASS: CIAM readiness restored"

printf '\n=== Negative database permission tests ===\n'

db <<'SQL'
SET ROLE ciam_app;

DO $$
DECLARE
    statement TEXT;
BEGIN
    FOREACH statement IN ARRAY ARRAY[
        'UPDATE identities SET roles = ARRAY[''administrator'']',
        'UPDATE identities SET password_hash = ''unauthorized''',
        'UPDATE identities SET enabled = TRUE',
        'DELETE FROM authentication_audit',
        'SELECT * FROM authentication_audit',
        'DELETE FROM sessions',
        'DROP TABLE identities',
        'CREATE TABLE unauthorized_table (id INT)'
    ]
    LOOP
        BEGIN
            EXECUTE statement;
            RAISE EXCEPTION 'Unauthorized statement accepted';
        EXCEPTION
            WHEN insufficient_privilege THEN
                NULL;
        END;
    END LOOP;

    RAISE NOTICE 'PASS INT-15: Eight unauthorized database operations denied';
END $$;

RESET ROLE;
SQL

printf '\n=== Authentication audit validation ===\n'

db <<'SQL'
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM authentication_audit
        WHERE event_type NOT IN (
            'login', 'refresh', 'refresh_replay', 'logout'
        )
        OR outcome NOT IN ('success', 'rejected')
    ) THEN
        RAISE EXCEPTION 'Unexpected audit event content';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM refresh_credentials
        WHERE token_digest !~ '^[0-9a-f]{64}$'
    ) THEN
        RAISE EXCEPTION 'Invalid refresh credential digest';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM authentication_audit
        WHERE event_type = 'refresh_replay'
          AND outcome = 'rejected'
    ) THEN
        RAISE EXCEPTION 'Missing replay audit event';
    END IF;

    RAISE NOTICE 'PASS INT-16: Audit content and digest validation';
END $$;
SQL

printf '\n=== Bounded concurrent authentication workload ===\n'

run_test load &
LOAD_PID=$!

while kill -0 "$LOAD_PID" 2>/dev/null; do
    docker stats --no-stream \
        --format '{{.Name}} {{.MemUsage}} CPU={{.CPUPerc}}' \
        "$APP" "$DB"
    sleep 1
done

wait "$LOAD_PID"

for container in "$APP" "$DB"; do
    test "$(docker inspect \
        --format '{{.State.OOMKilled}}' "$container")" = "false"

    test "$(docker inspect \
        --format '{{.State.Running}}' "$container")" = "true"

    test "$(docker inspect \
        --format '{{.HostConfig.Memory}}' "$container")" = "100663296"
done

wait_app

echo "PASS INT-17: Bounded workload within enforced memory limits"

printf '\n=== Final audit summary ===\n'

db <<'SQL'
SELECT identity_domain, event_type, outcome, COUNT(*)
FROM authentication_audit
GROUP BY identity_domain, event_type, outcome
ORDER BY identity_domain, event_type, outcome;
SQL

printf '\nPASS: All 17 CIAM integration scenarios completed.\n'
