#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "$0")/common.sh"

test "$#" -eq 3

IDENTITY="$1"
CSR="$2"
CERTIFICATE="$3"

[[ "$IDENTITY" =~ ^[a-z][a-z0-9-]*-[0-9]{2}\.ca\.dev\.resilience\.internal$ ]]

USAGE="$(node -e '
  const policy = require(process.argv[1]);
  const id = process.argv[2];
  const entries = policy.identities.filter(x => x.id === id);
  if (entries.length !== 1) {
    console.error("ERROR: Identity not authorized");
    process.exit(1);
  }
  const usage = entries[0].usage;
  if (!["serverAuth", "clientAuth", "serverAuth,clientAuth"].includes(usage)) {
    process.exit(1);
  }
  console.log(usage);
' "$POLICY" "$IDENTITY")"

test -f "$CSR"
test ! -L "$CSR"
test ! -e "$CERTIFICATE"
test ! -L "$CERTIFICATE"

"$OPENSSL" req -in "$CSR" -verify -noout

SUBJECT="$("$OPENSSL" req \
    -in "$CSR" -noout -subject -nameopt RFC2253)"

test "$SUBJECT" = "subject=CN=$IDENTITY"

BITS="$(policy_value instance_key_bits)"

KEY_INFO="$("$OPENSSL" req -in "$CSR" -noout -text)"

grep -q 'Public Key Algorithm: rsaEncryption' <<< "$KEY_INFO"

grep -q "Public-Key: ($BITS bit)" <<< "$KEY_INFO"

DAYS="$(policy_value instance_validity_days)"

"$OPENSSL" verify -x509_strict \
    -CAfile "$PKI/trust/root-ca.crt" \
    "$PKI/issuing/issuing-ca.crt"

"$OPENSSL" x509 \
    -in "$PKI/issuing/issuing-ca.crt" \
    -checkend "$((DAYS * 86400))" \
    -noout

EXTENSIONS="$(mktemp "$PKI/.extensions.XXXXXX")"

trap 'rm -f "$EXTENSIONS"' EXIT

cat > "$EXTENSIONS" <<CONF
[instance]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = $USAGE
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always,issuer
subjectAltName = DNS:$IDENTITY
CONF

"$OPENSSL" x509 -req \
    -in "$CSR" \
    -CA "$PKI/issuing/issuing-ca.crt" \
    -CAkey "$PKI/issuing/issuing-ca.key" \
    -set_serial "$(serial_number)" \
    -days "$DAYS" \
    -sha256 \
    -extfile "$EXTENSIONS" \
    -extensions instance \
    -out "$CERTIFICATE"

"$OPENSSL" verify -x509_strict \
    -CAfile "$PKI/trust/root-ca.crt" \
    -untrusted "$PKI/trust/issuing-ca.crt" \
    -verify_hostname "$IDENTITY" \
    "$CERTIFICATE"

SERIAL="$("$OPENSSL" x509 \
    -in "$CERTIFICATE" -noout -serial)"

printf '%s\t%s\t%s\t%s\n' \
    "$(date -u +%FT%TZ)" \
    "SIGNED" \
    "$IDENTITY" \
    "$SERIAL" \
    >> "$PKI/audit/signing.log"

echo "PASS: Authorized CSR signed for $IDENTITY"
