#!/usr/bin/env bash
set -euo pipefail

PROJECT="${1:-resilience-routing-test}"
URL="${2:-http://127.0.0.1:18080/whoami}"
GW1="${PROJECT}-ca-gateway-1-1"
GW2="${PROJECT}-ca-gateway-2-1"
ROUTER="${PROJECT}-global-router-1"

PASSED=0

cleanup() {
    docker exec "$GW1" rm -f /run/resilience/not-ready >/dev/null 2>&1 || true
    docker exec "$GW2" rm -f /run/resilience/not-ready >/dev/null 2>&1 || true
}

trap cleanup EXIT

pass() {
    PASSED=$((PASSED + 1))
    echo "PASS: $1"
}

region_status() {
    docker exec "$ROUTER" \
        wget -S -O /dev/null \
        "http://$1-regional-lb:8080/health/region" 2>&1 |
        awk '/HTTP\/1\.[01]/ {print $2; exit}'
}

check_region() {
    local actual
    actual=$(region_status "$1" || true)

    if [[ "$actual" != "$2" ]]; then
        echo "FAIL: $1 expected $2, received $actual"
        exit 1
    fi

    pass "$1 regional readiness = $2"
}

check_traffic() {
    local expected1="$1"
    local expected2="$2"
    local count1=0
    local count2=0
    local response

    for i in $(seq 1 20); do
        response=$(curl -fsS --max-time 5 "$URL")

        case "$response" in
            *'"region": "CA"'*'"instance": "ca-gateway-1"'*)
                count1=$((count1 + 1))
                ;;
            *'"region": "CA"'*'"instance": "ca-gateway-2"'*)
                count2=$((count2 + 1))
                ;;
            *)
                echo "FAIL: Unexpected response: $response"
                exit 1
                ;;
        esac
    done

    if [[ "$count1" != "$expected1" ||
          "$count2" != "$expected2" ]]; then
        echo "FAIL: Distribution GW1=$count1 GW2=$count2"
        exit 1
    fi

    pass "Traffic distribution GW1=$count1 GW2=$count2"
}

echo "ROUTING FOUNDATION REGRESSION"
date -u

cleanup
sleep 10

echo
echo "SCENARIO 1: Normal operation"
check_region ca 200
check_region us 200
check_traffic 10 10

echo
echo "SCENARIO 2: Partial degradation"
docker exec "$GW1" touch /run/resilience/not-ready
sleep 10
check_region ca 200
check_traffic 0 20

echo
echo "SCENARIO 3: Complete CA outage"
docker exec "$GW2" touch /run/resilience/not-ready
sleep 10
check_region ca 503
check_region us 200

for i in $(seq 1 20); do
    status=$(curl -sS --max-time 5 \
        -o /dev/null -w '%{http_code}' "$URL")

    if [[ "$status" != "503" ]]; then
        echo "FAIL: Expected HTTP 503, received $status"
        exit 1
    fi
done

pass "20/20 requests rejected without standby failover"

echo
echo "SCENARIO 4: Progressive recovery"
docker exec "$GW1" rm -f /run/resilience/not-ready
sleep 10
check_region ca 200
check_traffic 20 0

echo
echo "SCENARIO 5: Full restoration"
docker exec "$GW2" rm -f /run/resilience/not-ready
sleep 10
check_region ca 200
check_traffic 10 10

echo
echo "Passed: $PASSED / 12"
echo "RESULT: PASS"
