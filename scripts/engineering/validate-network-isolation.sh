#!/usr/bin/env bash

set -euo pipefail

passed=0
failed=0
errors=0

check() {
    local source="$1"
    local target="$2"
    local expected="$3"
    local ip output rc actual

    for container in "$source" "$target"; do
        if [[ "$(docker inspect -f '{{.State.Running}}' \
            "$container" 2>/dev/null)" != "true" ]]; then
            echo "ERROR: $container is not running"
            errors=$((errors + 1))
            return
        fi
    done

    ip=$(docker inspect -f \
        '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' \
        "$target")

    if [[ -z "$ip" ]]; then
        echo "ERROR: No target IP for $target"
        errors=$((errors + 1))
        return
    fi

    if output=$(docker exec "$source" nc -z -w 2 "$ip" 8080 2>&1); then
        rc=0
    else
        rc=$?
    fi

    case "$rc" in
        0) actual="allowed" ;;
        1) actual="blocked" ;;
        *)
            echo "ERROR: $source -> $target | Exit: $rc"
            echo "$output"
            errors=$((errors + 1))
            return
            ;;
    esac

    if [[ "$actual" == "$expected" ]]; then
        echo "PASS: $source -> $target | $actual"
        passed=$((passed + 1))
    else
        echo "FAIL: $source -> $target"
        echo "Expected: $expected | Actual: $actual"
        echo "$output"
        failed=$((failed + 1))
    fi
}

echo "=== REGIONAL AND DMZ ISOLATION ==="

P="resilience-network-test"

regional_check() {
    check "$P-$1-1" "$P-$2-probe-1" "$3"
}

regional_check ca-authorized-probe ca-data allowed
regional_check us-authorized-probe us-data allowed
regional_check dmz-probe ca-data blocked
regional_check dmz-probe us-data blocked
regional_check ca-app-probe ca-data blocked
regional_check us-app-probe us-data blocked
regional_check ca-authorized-probe us-data blocked
regional_check us-authorized-probe ca-data blocked
regional_check integration-probe ca-data blocked
regional_check integration-probe us-data blocked

echo
echo "=== SERVICE MICROSEGMENTATION ==="

P="resilience-isolation-test"
services="ca-gmt ca-wire ca-ledger us-gmt us-wire us-ledger"

for source in $services; do
    for target in $services; do
        expected="blocked"
        [[ "$source" == "$target" ]] && expected="allowed"

        check "$P-$source-app-1" \
              "$P-$target-db-1" "$expected"
    done
done

echo
echo "=== ENVIRONMENT ISOLATION ==="

environments="dev sit preprod prod"

for source in $environments; do
    for target in $environments; do
        expected="blocked"
        [[ "$source" == "$target" ]] && expected="allowed"

        check "resilience-sim-$source-ca-gmt-app-1" \
              "resilience-sim-$target-ca-gmt-db-1" \
              "$expected"
    done
done

echo
echo "=== VALIDATION SUMMARY ==="
echo "Passed: $passed / 62"
echo "Failed: $failed"
echo "Errors: $errors"

if [[ "$passed" -eq 62 && "$failed" -eq 0 && "$errors" -eq 0 ]]; then
    echo "RESULT: PASS"
else
    echo "RESULT: FAIL"
    exit 1
fi
