#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "$0")/common.sh"

test "$#" -eq 3

IDENTITY="$1"
CERTIFICATE="$2"
KEY="$3"

USAGE="$(node -e '
  const p = require(process.argv[1]);
  const matches = p.identities.filter(x => x.id === process.argv[2]);
  if (matches.length !== 1) process.exit(1);
  const usage = matches[0].usage;
  if (!["serverAuth", "clientAuth", "serverAuth,clientAuth"].includes(usage)) {
    process.exit(1);
  }
  console.log(usage);
' "$POLICY" "$IDENTITY")"

test -f "$CERTIFICATE"
test ! -L "$CERTIFICATE"
test -f "$KEY"
test ! -L "$KEY"

if [[ "$(uname -s)" = "Darwin" ]]; then
    MODE="$(stat -f '%Lp' "$KEY")"
else
    MODE="$(stat -c '%a' "$KEY")"
fi

test "$MODE" = "600"

"$OPENSSL" verify -x509_strict \
    -CAfile "$PKI/trust/root-ca.crt" \
    -untrusted "$PKI/trust/issuing-ca.crt" \
    -verify_hostname "$IDENTITY" \
    "$CERTIFICATE"

SAN="$("$OPENSSL" x509 \
    -in "$CERTIFICATE" -noout -ext subjectAltName |
    tail -n 1 | sed 's/^[[:space:]]*//')"

test "$SAN" = "DNS:$IDENTITY"

"$OPENSSL" x509 -in "$CERTIFICATE" \
    -noout -ext basicConstraints |
    grep -q 'CA:FALSE'

if [[ "$USAGE" == *serverAuth* ]]; then
    "$OPENSSL" verify -x509_strict \
        -CAfile "$PKI/trust/root-ca.crt" \
        -untrusted "$PKI/trust/issuing-ca.crt" \
        -purpose sslserver "$CERTIFICATE"
fi

if [[ "$USAGE" == *clientAuth* ]]; then
    "$OPENSSL" verify -x509_strict \
        -CAfile "$PKI/trust/root-ca.crt" \
        -untrusted "$PKI/trust/issuing-ca.crt" \
        -purpose sslclient "$CERTIFICATE"
fi

KEY_HASH="$("$OPENSSL" pkey \
    -in "$KEY" -pubout -outform DER |
    "$OPENSSL" dgst -sha256)"

CERT_HASH="$("$OPENSSL" x509 \
    -in "$CERTIFICATE" -pubkey -noout |
    "$OPENSSL" pkey -pubin -outform DER |
    "$OPENSSL" dgst -sha256)"

test "$KEY_HASH" = "$CERT_HASH"

WARNING_DAYS="$(policy_value expiry_warning_days)"

"$OPENSSL" x509 \
    -in "$CERTIFICATE" \
    -checkend "$((WARNING_DAYS * 86400))" \
    -noout

echo "PASS: Certificate readiness — $IDENTITY"
