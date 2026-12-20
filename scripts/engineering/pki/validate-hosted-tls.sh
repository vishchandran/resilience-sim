#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../../.."

# Never replace an existing local CA.
if [[ -e secrets/dev/pki ]]; then
    echo "FAIL: Existing PKI directory detected"
    exit 1
fi

export PKI_OPENSSL="${PKI_OPENSSL:-openssl}"

cleanup() {
    rm -rf secrets/dev/pki
}

trap cleanup EXIT

echo "=== Generate disposable hosted DEV CA ==="

bash scripts/engineering/pki/initialize-ca.sh

for service in ciam-01 gateway-01 gmt-01 gmt-02
do
    bash scripts/engineering/pki/issue-certificate.sh \
        "${service}.ca.dev.resilience.internal"
done

echo "=== Validate DEV CA-backed interoperability ==="

GATEWAY_VALIDATION_TLS_MODE=dev-ca \
bash scripts/engineering/gateway/validate-interoperability.sh

echo "=== Validate TLS and mutual TLS boundaries ==="

bash scripts/engineering/pki/validate-tls-boundaries.sh

for prefix in \
    resilience-ciam-validation- \
    resilience-tls-validation-
do
    if docker ps -a --format '{{.Names}}' |
        grep "^$prefix"
    then
        echo "FAIL: Validation containers remain"
        exit 1
    fi

    if docker network ls --format '{{.Name}}' |
        grep "^$prefix"
    then
        echo "FAIL: Validation networks remain"
        exit 1
    fi

    if docker volume ls --format '{{.Name}}' |
        grep "^$prefix"
    then
        echo "FAIL: Validation volumes remain"
        exit 1
    fi
done

echo "PASS: Hosted TLS validation"
echo "PASS: Temporary infrastructure cleanup"
