#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"

umask 077

OPENSSL="${PKI_OPENSSL:-openssl}"
export PKI_OPENSSL="$OPENSSL"

WORK="$(mktemp -d "${TMPDIR:-/tmp}/resilience-pki.XXXXXX")"

trap 'rm -rf "$WORK"' EXIT

mkdir -p "$WORK/config" "$WORK/scripts/engineering"

cp -R "$ROOT/config/pki" "$WORK/config/"
cp -R "$ROOT/scripts/engineering/pki" \
    "$WORK/scripts/engineering/"

cd "$WORK"

SCRIPTS="$WORK/scripts/engineering/pki"
PKI="$WORK/secrets/dev/pki"

COUNT=0

pass() {
    COUNT=$((COUNT + 1))
    echo "PASS $1: $2"
}

reject() {
    local id="$1"
    local description="$2"

    shift 2

    if "$@" > "$WORK/rejected-output.txt" 2>&1; then
        echo "FAIL $id: Unexpected acceptance"
        exit 1
    fi

    pass "$id" "$description"
}

key_hash() {
    "$OPENSSL" pkey \
        -in "$1" -pubout -outform DER |
        "$OPENSSL" dgst -sha256
}

inventory_hash() {
    python3 - "$PKI" <<'PY'
import hashlib
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
digest = hashlib.sha256()

for path in sorted(root.rglob("*")):
    if path.is_file() and path.relative_to(root).as_posix() != "audit/signing.log":
        digest.update(str(path.relative_to(root)).encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())

print(digest.hexdigest())
PY
}

echo "=== Provision disposable validation PKI ==="

bash "$SCRIPTS/initialize-ca.sh"

IDENTITIES="$(node -e '
  for (const i of require("./config/pki/issuance-policy.json").identities) {
    console.log(i.id);
  }
')"

while IFS= read -r IDENTITY
do
    bash "$SCRIPTS/issue-certificate.sh" "$IDENTITY"
done <<< "$IDENTITIES"

EXPECTED_IDENTITIES="$(printf '%s\n' "$IDENTITIES" | awk 'NF {n++} END {print n+0}')"
test "$EXPECTED_IDENTITIES" -eq 9

ROOT_CA="$PKI/trust/root-ca.crt"
ISSUER="$PKI/trust/issuing-ca.crt"

IDENTITY="gmt-01.ca.dev.resilience.internal"
OTHER="gmt-02.ca.dev.resilience.internal"

INSTANCE="$PKI/instances/$IDENTITY"
OTHER_INSTANCE="$PKI/instances/$OTHER"

CERT="$INSTANCE/instance.crt"
KEY="$INSTANCE/instance.key"
CSR="$INSTANCE/instance.csr"

BEFORE="$(inventory_hash)"

"$OPENSSL" verify -x509_strict -check_ss_sig \
    -CAfile "$ROOT_CA" "$ROOT_CA"

pass PKI-01 "Root CA self-signature and trust"

"$OPENSSL" verify -x509_strict \
    -CAfile "$ROOT_CA" "$ISSUER"

pass PKI-02 "Intermediate CA trust"

while IFS= read -r ID
do
    "$OPENSSL" verify -x509_strict \
        -CAfile "$ROOT_CA" \
        -untrusted "$ISSUER" \
        "$PKI/instances/$ID/instance.crt"
done <<< "$IDENTITIES"

pass PKI-03 "All instance certificate chains"

while IFS= read -r ID
do
    "$OPENSSL" verify \
        -CAfile "$ROOT_CA" \
        -untrusted "$ISSUER" \
        -verify_hostname "$ID" \
        "$PKI/instances/$ID/instance.crt"
done <<< "$IDENTITIES"

pass PKI-04 "All instance hostnames"

while IFS= read -r ID
do
    USAGE="$(node -e '
      const p = require("./config/pki/issuance-policy.json");
      const i = p.identities.filter(x => x.id === process.argv[1]);
      if (i.length !== 1) process.exit(1);
      console.log(i[0].usage);
    ' "$ID")"

    if [[ "$USAGE" == *clientAuth* ]]; then
        "$OPENSSL" verify -x509_strict \
            -CAfile "$ROOT_CA" \
            -untrusted "$ISSUER" \
            -purpose sslclient \
            "$PKI/instances/$ID/instance.crt"
    fi

    if [[ "$USAGE" == *serverAuth* ]]; then
        "$OPENSSL" verify -x509_strict \
            -CAfile "$ROOT_CA" \
            -untrusted "$ISSUER" \
            -purpose sslserver \
            "$PKI/instances/$ID/instance.crt"
    fi
done <<< "$IDENTITIES"

pass PKI-05 "Policy-authorized client and server purposes"

while IFS= read -r ID
do
    bash "$SCRIPTS/validate-certificate.sh" \
        "$ID" \
        "$PKI/instances/$ID/instance.crt" \
        "$PKI/instances/$ID/instance.key"
done <<< "$IDENTITIES"

pass PKI-06 "All certificate/key pairs and readiness"

{
    for FILE in "$PKI"/instances/*/instance.key
    do
        key_hash "$FILE"
    done
} > "$WORK/key-hashes.txt"

test "$(sort -u "$WORK/key-hashes.txt" | wc -l | tr -d ' ')" = "$EXPECTED_IDENTITIES"

{
    for FILE in \
        "$PKI/root/root-ca.crt" \
        "$PKI/issuing/issuing-ca.crt" \
        "$PKI"/instances/*/instance.crt
    do
        "$OPENSSL" x509 -in "$FILE" -noout -serial
    done
} > "$WORK/serials.txt"

test "$(sort -u "$WORK/serials.txt" | wc -l | tr -d ' ')" = "$((EXPECTED_IDENTITIES + 2))"

pass PKI-07 "Nine unique instance keys and eleven unique serials"

python3 - "$PKI" "$EXPECTED_IDENTITIES" <<'PY'
import pathlib
import stat
import sys

root = pathlib.Path(sys.argv[1])
expected = int(sys.argv[2])

keys = list(root.rglob("*.key"))
assert len(keys) == expected + 2

for key in keys:
    assert not key.is_symlink()
    assert stat.S_IMODE(key.stat().st_mode) == 0o600

for directory in [root, *root.rglob("*")]:
    if directory.is_dir():
        assert not directory.is_symlink()
        assert stat.S_IMODE(directory.stat().st_mode) == 0o700
PY

pass PKI-08 "Protected key and directory permissions"

reject PKI-09 "Unauthorized instance rejected" \
    bash "$SCRIPTS/issue-certificate.sh" \
    "unknown-01.ca.dev.resilience.internal"

reject PKI-10 "Incorrect CSR identity rejected" \
    bash "$SCRIPTS/sign-csr.sh" \
    "$IDENTITY" "$OTHER_INSTANCE/instance.csr" \
    "$WORK/wrong-identity.crt"

printf 'invalid CSR\n' > "$WORK/malformed.csr"

reject PKI-11 "Malformed CSR rejected" \
    bash "$SCRIPTS/sign-csr.sh" \
    "$IDENTITY" "$WORK/malformed.csr" \
    "$WORK/malformed.crt"

"$OPENSSL" genpkey \
    -algorithm RSA \
    -pkeyopt rsa_keygen_bits:1024 \
    -out "$WORK/weak.key" 2>/dev/null

"$OPENSSL" req -new -sha256 \
    -key "$WORK/weak.key" \
    -subj "/CN=$IDENTITY" \
    -out "$WORK/weak.csr"

reject PKI-12 "Insufficient key strength rejected" \
    bash "$SCRIPTS/sign-csr.sh" \
    "$IDENTITY" "$WORK/weak.csr" "$WORK/weak.crt"

reject PKI-13 "Incorrect hostname rejected" \
    "$OPENSSL" verify \
    -CAfile "$ROOT_CA" \
    -untrusted "$ISSUER" \
    -verify_hostname "$OTHER" "$CERT"

"$OPENSSL" req -new -x509 -sha256 \
    -newkey rsa:2048 -noenc \
    -subj "/CN=Untrusted Test CA" \
    -days 1 \
    -keyout "$WORK/untrusted.key" \
    -out "$WORK/untrusted.crt" 2>/dev/null

reject PKI-14 "Untrusted certificate rejected" \
    "$OPENSSL" verify \
    -CAfile "$ROOT_CA" \
    -untrusted "$ISSUER" \
    "$WORK/untrusted.crt"

reject PKI-15 "Mismatched private key rejected" \
    bash "$SCRIPTS/validate-certificate.sh" \
    "$IDENTITY" "$CERT" "$OTHER_INSTANCE/instance.key"

FUTURE="$(python3 -c 'import time; print(int(time.time()) + 91*86400)')"

reject PKI-16 "Expired instance certificate rejected" \
    "$OPENSSL" verify \
    -attime "$FUTURE" \
    -CAfile "$ROOT_CA" \
    -untrusted "$ISSUER" "$CERT"

cat > "$WORK/short-lived.cnf" <<CONF
[instance]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth,clientAuth
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always,issuer
subjectAltName = DNS:$IDENTITY
CONF

"$OPENSSL" x509 -req \
    -in "$CSR" \
    -CA "$ISSUER" \
    -CAkey "$PKI/issuing/issuing-ca.key" \
    -set_serial "0x02$("$OPENSSL" rand -hex 15)" \
    -days 29 \
    -sha256 \
    -extfile "$WORK/short-lived.cnf" \
    -extensions instance \
    -out "$WORK/short-lived.crt"

"$OPENSSL" verify -x509_strict \
    -CAfile "$ROOT_CA" \
    -untrusted "$ISSUER" \
    -verify_hostname "$IDENTITY" \
    "$WORK/short-lived.crt"

reject PKI-17 "Valid certificate below 30-day readiness threshold rejected" \
    bash "$SCRIPTS/validate-certificate.sh" \
    "$IDENTITY" "$WORK/short-lived.crt" "$KEY"

reject PKI-18 "Duplicate instance provisioning rejected" \
    bash "$SCRIPTS/issue-certificate.sh" "$IDENTITY"

reject PKI-19 "Existing CA replacement rejected" \
    bash "$SCRIPTS/initialize-ca.sh"

"$OPENSSL" genpkey \
    -algorithm RSA \
    -pkeyopt rsa_keygen_bits:2048 \
    -out "$WORK/replacement.key" 2>/dev/null

"$OPENSSL" req -new -sha256 \
    -key "$WORK/replacement.key" \
    -subj "/CN=$IDENTITY" \
    -out "$WORK/replacement.csr"

bash "$SCRIPTS/sign-csr.sh" \
    "$IDENTITY" "$WORK/replacement.csr" \
    "$WORK/replacement.crt"

bash "$SCRIPTS/validate-certificate.sh" \
    "$IDENTITY" "$WORK/replacement.crt" \
    "$WORK/replacement.key"

test "$(key_hash "$KEY")" != \
     "$(key_hash "$WORK/replacement.key")"

test "$("$OPENSSL" x509 -in "$CERT" -noout -serial)" != \
     "$("$OPENSSL" x509 -in "$WORK/replacement.crt" -noout -serial)"

pass PKI-20 "Replacement ready; original identity not activated or replaced"

"$OPENSSL" x509 -req \
    -in "$OTHER_INSTANCE/instance.csr" \
    -CA "$CERT" \
    -CAkey "$KEY" \
    -set_serial "0x03$("$OPENSSL" rand -hex 15)" \
    -days 1 \
    -sha256 \
    -out "$WORK/invalid-subordinate.crt"

cat "$ISSUER" "$CERT" > "$WORK/invalid-chain.crt"

reject PKI-21 "Non-CA instance cannot issue trusted certificates" \
    "$OPENSSL" verify -x509_strict \
    -CAfile "$ROOT_CA" \
    -untrusted "$WORK/invalid-chain.crt" \
    "$WORK/invalid-subordinate.crt"

CUSTOMER_IDENTITY="customer-01.ca.dev.resilience.internal"
CUSTOMER_CERT="$PKI/instances/$CUSTOMER_IDENTITY/instance.crt"

reject PKI-23 "Customer server-only certificate rejected for client authentication" \
    "$OPENSSL" verify -x509_strict \
    -CAfile "$ROOT_CA" \
    -untrusted "$ISSUER" \
    -purpose sslclient "$CUSTOMER_CERT"

test "$(wc -l < "$PKI/audit/signing.log" | tr -d ' ')" = "$((EXPECTED_IDENTITIES + 1))"

REPLACEMENT_SERIAL="$("$OPENSSL" x509 \
    -in "$WORK/replacement.crt" -noout -serial)"

tail -n 1 "$PKI/audit/signing.log" |
    grep -F "$REPLACEMENT_SERIAL"

echo "PASS: Replacement signing audit retained"

AFTER="$(inventory_hash)"

test "$BEFORE" = "$AFTER"

pass PKI-22 "Existing validation PKI material preserved"


INGRESS_IDENTITY="ingress-01.ca.dev.resilience.internal"
FRONTEND_IDENTITY="frontend-01.ca.dev.resilience.internal"

INGRESS_CERT="$PKI/instances/$INGRESS_IDENTITY/instance.crt"
FRONTEND_CERT="$PKI/instances/$FRONTEND_IDENTITY/instance.crt"

"$OPENSSL" verify -x509_strict \
    -CAfile "$ROOT_CA" \
    -untrusted "$ISSUER" \
    -purpose sslclient "$INGRESS_CERT"

pass PKI-24 "Internal ingress client authentication accepted"

reject PKI-25 "Client-only ingress rejected for server authentication" \
    "$OPENSSL" verify -x509_strict \
    -CAfile "$ROOT_CA" \
    -untrusted "$ISSUER" \
    -purpose sslserver "$INGRESS_CERT"

"$OPENSSL" verify -x509_strict \
    -CAfile "$ROOT_CA" \
    -untrusted "$ISSUER" \
    -purpose sslserver \
    -verify_hostname "$FRONTEND_IDENTITY" \
    "$FRONTEND_CERT"

pass PKI-26 "Frontend server authentication accepted"

reject PKI-27 "Server-only frontend rejected for client authentication" \
    "$OPENSSL" verify -x509_strict \
    -CAfile "$ROOT_CA" \
    -untrusted "$ISSUER" \
    -purpose sslclient "$FRONTEND_CERT"

test "$COUNT" -eq 27

echo "PASS: All 27 PKI validation scenarios completed."
echo "PASS: Disposable PKI cleanup scheduled on exit."
