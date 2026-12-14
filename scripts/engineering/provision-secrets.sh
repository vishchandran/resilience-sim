#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

umask 077

for env in dev sit preprod prod; do
    directory="secrets/${env}"
    file="${directory}/db-password.secret"

    mkdir -p "$directory"
    chmod 700 secrets "$directory"

    if ! git check-ignore -q "$file"; then
        echo "ERROR: Secret path is not Git excluded."
        exit 1
    fi

    if [[ -e "$file" ]]; then
        echo "RETAINED: ${env} database credential"
    else
        (
            set -o noclobber
            openssl rand -hex 32 > "$file"
        )
        echo "GENERATED: ${env} database credential"
    fi

    chmod 600 "$file"
done

echo "Secret provisioning complete."
