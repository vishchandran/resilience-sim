#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$REPO_ROOT"

umask 077

OPENSSL="${PKI_OPENSSL:-openssl}"

if ! "$OPENSSL" version | grep -q '^OpenSSL 3\.'; then
    echo "ERROR: OpenSSL 3 required" >&2
    exit 1
fi

POLICY="$REPO_ROOT/config/pki/issuance-policy.json"

PKI="$REPO_ROOT/secrets/dev/pki"

policy_value() {
    node -e '
      const p = require(process.argv[1]);
      const v = p[process.argv[2]];
      if (!Number.isInteger(v) || v <= 0) process.exit(1);
      console.log(v);
    ' "$POLICY" "$1"
}

protected_dir() {
    local directory="$1"

    if [[ -L "$directory" ]]; then
        echo "ERROR: Symbolic link rejected" >&2
        exit 1
    fi

    mkdir -p "$directory"
    chmod 700 "$directory"
}

for directory in \
    "$REPO_ROOT/secrets" \
    "$REPO_ROOT/secrets/dev" \
    "$PKI" \
    "$PKI/root" \
    "$PKI/issuing" \
    "$PKI/trust" \
    "$PKI/instances" \
    "$PKI/audit"
do
    protected_dir "$directory"
done

acquire_lock() {
    LOCK="$PKI/.issuance-lock"

    if ! mkdir "$LOCK"; then
        echo "ERROR: PKI operation already active" >&2
        exit 1
    fi
}

serial_number() {
    printf '0x01%s\n' "$("$OPENSSL" rand -hex 15)"
}
