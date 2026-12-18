#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "$0")/common.sh"

acquire_lock

WORK=""

cleanup() {
    if [[ -n "$WORK" ]]; then
        rm -rf "$WORK"
    fi
    rmdir "$LOCK"
}

trap cleanup EXIT

for directory in root issuing trust
do
    if [[ -n "$(ls -A "$PKI/$directory")" ]]; then
        echo "ERROR: Existing CA material; replacement prohibited"
        exit 1
    fi
done

WORK="$(mktemp -d "$PKI/.ca-build.XXXXXX")"

mkdir "$WORK/root" "$WORK/issuing" "$WORK/trust"

CA_BITS="$(policy_value ca_key_bits)"
ROOT_DAYS="$(policy_value root_validity_days)"
ISSUER_DAYS="$(policy_value issuer_validity_days)"

test "$ROOT_DAYS" -gt "$ISSUER_DAYS"

cat > "$WORK/root.cnf" <<'CONF'
[req]
distinguished_name = dn
prompt = no
x509_extensions = root_ca

[dn]
CN = Resilience DEV Root CA
O = Resilience Simulation

[root_ca]
basicConstraints = critical,CA:TRUE,pathlen:1
keyUsage = critical,keyCertSign,cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always
CONF

cat > "$WORK/issuer.cnf" <<'CONF'
[issuing_ca]
basicConstraints = critical,CA:TRUE,pathlen:0
keyUsage = critical,keyCertSign,cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always,issuer
CONF

echo "=== Generate protected root CA ==="

"$OPENSSL" genpkey \
    -algorithm RSA \
    -pkeyopt "rsa_keygen_bits:$CA_BITS" \
    -out "$WORK/root/root-ca.key" \
    2>/dev/null

"$OPENSSL" req -new -x509 \
    -sha256 \
    -key "$WORK/root/root-ca.key" \
    -config "$WORK/root.cnf" \
    -days "$ROOT_DAYS" \
    -set_serial "$(serial_number)" \
    -out "$WORK/root/root-ca.crt"

echo "=== Generate intermediate CA ==="

"$OPENSSL" genpkey \
    -algorithm RSA \
    -pkeyopt "rsa_keygen_bits:$CA_BITS" \
    -out "$WORK/issuing/issuing-ca.key" \
    2>/dev/null

"$OPENSSL" req -new -sha256 \
    -key "$WORK/issuing/issuing-ca.key" \
    -subj "/O=Resilience Simulation/CN=Resilience DEV Issuing CA" \
    -out "$WORK/issuing/issuing-ca.csr"

"$OPENSSL" x509 -req \
    -in "$WORK/issuing/issuing-ca.csr" \
    -CA "$WORK/root/root-ca.crt" \
    -CAkey "$WORK/root/root-ca.key" \
    -set_serial "$(serial_number)" \
    -days "$ISSUER_DAYS" \
    -sha256 \
    -extfile "$WORK/issuer.cnf" \
    -extensions issuing_ca \
    -out "$WORK/issuing/issuing-ca.crt"

"$OPENSSL" verify -x509_strict \
    -CAfile "$WORK/root/root-ca.crt" \
    "$WORK/issuing/issuing-ca.crt"

cp "$WORK/root/root-ca.crt" \
    "$WORK/trust/root-ca.crt"

cp "$WORK/issuing/issuing-ca.crt" \
    "$WORK/trust/issuing-ca.crt"

chmod 600 "$WORK/root/root-ca.key"
chmod 600 "$WORK/issuing/issuing-ca.key"

for directory in root issuing trust
do
    cp "$WORK/$directory/"* "$PKI/$directory/"
done

printf '%s\n' \
    "$(date -u +%FT%TZ) DEV_CA_INITIALIZED" \
    >> "$PKI/audit/ca-events.log"

echo "PASS: DEV root and issuing CA initialized"
echo "PASS: Public trust material established"
