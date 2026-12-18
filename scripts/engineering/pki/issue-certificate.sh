#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "$0")/common.sh"

test "$#" -eq 1

IDENTITY="$1"

[[ "$IDENTITY" =~ ^[a-z][a-z0-9-]*-[0-9]{2}\.ca\.dev\.resilience\.internal$ ]]

node -e '
  const policy = require(process.argv[1]);
  if (policy.identities.filter(x => x.id === process.argv[2]).length !== 1) {
    console.error("ERROR: Identity not authorized");
    process.exit(1);
  }
' "$POLICY" "$IDENTITY"

acquire_lock

WORK=""

cleanup() {
    if [[ -n "$WORK" ]]; then
        rm -rf "$WORK"
    fi
    rmdir "$LOCK"
}

trap cleanup EXIT

DESTINATION="$PKI/instances/$IDENTITY"

if [[ -e "$DESTINATION" || -L "$DESTINATION" ]]; then
    echo "ERROR: Existing identity; replacement prohibited"
    exit 1
fi

WORK="$(mktemp -d "$PKI/instances/.instance.XXXXXX")"

BITS="$(policy_value instance_key_bits)"

"$OPENSSL" genpkey \
    -algorithm RSA \
    -pkeyopt "rsa_keygen_bits:$BITS" \
    -out "$WORK/instance.key" \
    2>/dev/null

"$OPENSSL" req -new -sha256 \
    -key "$WORK/instance.key" \
    -subj "/CN=$IDENTITY" \
    -out "$WORK/instance.csr"

bash scripts/engineering/pki/sign-csr.sh \
    "$IDENTITY" \
    "$WORK/instance.csr" \
    "$WORK/instance.crt"

cat "$WORK/instance.crt" \
    "$PKI/trust/issuing-ca.crt" \
    > "$WORK/chain.crt"

KEY_HASH="$("$OPENSSL" pkey \
    -in "$WORK/instance.key" -pubout -outform DER |
    "$OPENSSL" dgst -sha256)"

CERT_HASH="$("$OPENSSL" x509 \
    -in "$WORK/instance.crt" -pubkey -noout |
    "$OPENSSL" pkey -pubin -outform DER |
    "$OPENSSL" dgst -sha256)"

test "$KEY_HASH" = "$CERT_HASH"

chmod 600 "$WORK/instance.key"

SERIAL="$("$OPENSSL" x509 \
    -in "$WORK/instance.crt" -noout -serial)"

mv "$WORK" "$DESTINATION"
WORK=""

printf '%s\t%s\t%s\t%s\n' \
    "$(date -u +%FT%TZ)" \
    "ISSUED" \
    "$IDENTITY" \
    "$SERIAL" \
    >> "$PKI/audit/issuance.log"

echo "PASS: Protected identity installed: $IDENTITY"
