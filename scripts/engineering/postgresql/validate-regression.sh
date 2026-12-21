#!/usr/bin/env bash
set -euo pipefail

IMAGE="${POSTGRES_VALIDATION_IMAGE:?Managed PostgreSQL image required}"

NAME="postgres-regression-$$"
VOLUME="${NAME}-data"
SECRET_DIR="$(mktemp -d)"
PASSWORD_FILE="$SECRET_DIR/password"

cleanup() {
  local result=$?
  trap - EXIT
  set +e

  if docker container inspect "$NAME" >/dev/null 2>&1; then
    docker rm -f "$NAME" >/dev/null || result=1
  fi

  if docker volume inspect "$VOLUME" >/dev/null 2>&1; then
    docker volume rm "$VOLUME" >/dev/null || result=1
  fi

  rm -rf "$SECRET_DIR" || result=1

  if [[ "$result" -eq 0 ]]; then
    echo "PASS: PostgreSQL temporary resources removed"
    echo "PASS: PostgreSQL functional regression — 10/10"
  else
    echo "FAIL: PostgreSQL regression or cleanup"
  fi

  exit "$result"
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

openssl rand -hex 32 > "$PASSWORD_FILE"
chmod 644 "$PASSWORD_FILE"

test "$(docker image inspect "$IMAGE" \
  --format '{{.Architecture}}')" = arm64

docker volume create "$VOLUME" >/dev/null

start_db() {
  docker run -d \
    --name "$NAME" \
    --network none \
    --memory 96m \
    --memory-swap 96m \
    --cpus 0.25 \
    -e POSTGRES_USER=resilience \
    -e POSTGRES_DB=resilience \
    -e POSTGRES_PASSWORD_FILE=/run/secrets/password \
    -v "$PASSWORD_FILE:/run/secrets/password:ro" \
    -v "$VOLUME:/var/lib/postgresql/data" \
    "$IMAGE" \
    -c shared_buffers=16MB \
    -c max_connections=10 \
    -c work_mem=1MB \
    -c maintenance_work_mem=8MB \
    >/dev/null
}

db() {
  docker exec -i "$NAME" sh -ec '
    export PGPASSWORD="$(cat /run/secrets/password)"
    exec psql -X -v ON_ERROR_STOP=1 \
      -h 127.0.0.1 \
      -U resilience -d resilience "$@"
  ' sh "$@"
}

wait_db() {
  local attempt

  for attempt in $(seq 1 90); do
    if db -Atc 'SELECT 1' 2>/dev/null | grep -qx 1; then
      return 0
    fi
    sleep 1
  done

  docker logs "$NAME" >&2
  return 1
}

echo "=== PG-01: Database initialization ==="
start_db
wait_db
echo "PASS: PG-01"

echo "=== PG-02: PostgreSQL version ==="
VERSION="$(db -Atc 'SHOW server_version')"
echo "$VERSION"
[[ "$VERSION" == 17.* ]]
echo "PASS: PG-02"

echo "=== PG-03: SCRAM authentication ==="

test "$(db -Atc "
  SELECT count(*) FROM pg_hba_file_rules
  WHERE error IS NOT NULL
     OR auth_method IS DISTINCT FROM 'scram-sha-256'
")" = 0

test "$(db -Atc "
  SELECT count(*) FROM pg_hba_file_rules
  WHERE auth_method = 'scram-sha-256'
")" -gt 0

test "$(db -Atc "
  SELECT count(*) FROM pg_authid
  WHERE rolname = 'resilience'
    AND rolpassword LIKE 'SCRAM-SHA-256%'
")" = 1

if docker exec \
  -e PGPASSWORD=invalid-regression-password \
  "$NAME" \
  psql -X -w -h 127.0.0.1 \
    -U resilience -d resilience \
    -Atc 'SELECT 1' \
    > "$SECRET_DIR/negative-auth.log" 2>&1
then
  echo "FAIL: Invalid password accepted"
  exit 1
fi

grep -F "password authentication failed" \
  "$SECRET_DIR/negative-auth.log"

echo "PASS: PG-03"

echo "=== PG-04: Non-root execution ==="

test "$(docker exec "$NAME" \
  awk '/^Uid:/ {print $2}' /proc/1/status)" = 70

echo "PASS: PG-04"

echo "=== PG-05: Transaction commit ==="

db <<'SQL'
CREATE TABLE regression_test (
  id integer PRIMARY KEY,
  amount integer NOT NULL
);
BEGIN;
INSERT INTO regression_test VALUES (1, 100);
COMMIT;
SQL

test "$(db -Atc \
  'SELECT amount FROM regression_test WHERE id=1')" = 100

echo "PASS: PG-05"

echo "=== PG-06: Transaction rollback ==="

db <<'SQL'
BEGIN;
UPDATE regression_test SET amount=200 WHERE id=1;
ROLLBACK;
SQL

test "$(db -Atc \
  'SELECT amount FROM regression_test WHERE id=1')" = 100

echo "PASS: PG-06"

echo "=== PG-07: Restart recovery ==="

docker restart "$NAME" >/dev/null
wait_db

test "$(db -Atc \
  'SELECT amount FROM regression_test WHERE id=1')" = 100

echo "PASS: PG-07"

echo "=== PG-08: Container replacement ==="

docker stop -t 30 "$NAME" >/dev/null
docker rm "$NAME" >/dev/null

start_db
wait_db

test "$(db -Atc \
  'SELECT amount FROM regression_test WHERE id=1')" = 100

echo "PASS: PG-08"

echo "=== PG-09: Resource validation ==="

docker stats --no-stream "$NAME"

test "$(docker inspect "$NAME" \
  --format '{{.HostConfig.Memory}}')" = 100663296

test "$(docker inspect "$NAME" \
  --format '{{.State.OOMKilled}}')" = false

echo "PASS: PG-09"

echo "=== PG-10: Graceful shutdown ==="

docker stop -t 30 "$NAME" >/dev/null

test "$(docker inspect "$NAME" \
  --format '{{.State.ExitCode}}')" = 0

echo "PASS: PG-10"
