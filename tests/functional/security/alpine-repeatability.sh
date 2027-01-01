#!/usr/bin/env bash
# Usage: bash tests/functional/security/alpine-repeatability.sh /absolute/locked-directory
set -Eeuo pipefail
[[ "${SEC004_OPERATIONAL_MODE:-}" == qualify ]] || exit 78
root="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$root"
dir="$(cd "$1" && pwd)"
lock=config/security/sec004-alpine-transaction.json
cmp "$dir/lock.json" "$lock"
digest="$(shasum -a 256 "$lock" | cut -d' ' -f1)"
for pass in 1 2; do
    run="$(date -u +%Y%m%dT%H%M%SZ)-$$$pass"
    node scripts/engineering/security/alpine-transaction.mjs build "$dir" "$digest" "$run"
    for component in python-runtime reference-service; do
        cmp "$dir/material/after" "$dir/$run/$component.installed"
    done
    echo "PASS: $run matched the complete locked inventory for both components"
done
