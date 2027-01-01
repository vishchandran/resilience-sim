#!/usr/bin/env bash
set -Eeuo pipefail

validate_inputs() {
    [[ $# -eq 4 ]] || return 64

    local image="$1"
    local repository="$2"
    local package="$3"
    local version="$4"

    [[ "$image" =~ ^(docker\.io/library/)?(python|alpine|postgres):[a-zA-Z0-9._-]+@sha256:[a-f0-9]{64}$ ]] \
        || return 64

    [[ "$repository" =~ ^https://dl-cdn\.alpinelinux\.org/alpine/v3\.[0-9]+/(main|community)$ ]] \
        || return 64

    [[ "$package" =~ ^[a-zA-Z0-9][a-zA-Z0-9._+-]*$ ]] \
        || return 64

    [[ "$version" =~ ^[0-9][a-zA-Z0-9._+-]*-r[0-9]+$ ]] \
        || return 64
}

main() {
    [[ $# -eq 5 ]] || exit 64

    validate_inputs "$1" "$2" "$3" "$4" || exit 64

    local image="$1"
    local repository="$2"
    local package="$3"
    local version="$4"
    local output="$5"

    [[ ! -e "$output" ]] || exit 65

    mkdir -m 700 "$output"

    output="$(cd "$output" && pwd -P)"

    docker pull --platform linux/arm64 "$image"

    [[ "$(docker image inspect "$image" \
        --format '{{.Os}}/{{.Architecture}}')" == "linux/arm64" ]]

    (
        container_id=""

        cleanup_acquisition() {
            local rc=$?
            trap - EXIT
            if [[ -n "$container_id" ]]; then
                if ! docker rm -f "$container_id" >/dev/null; then
                    echo "ERROR: Acquisition container cleanup failed" >&2
                    rc=1
                fi
            fi
            exit "$rc"
        }

        trap cleanup_acquisition EXIT
        trap 'exit 130' INT
        trap 'exit 143' TERM

        container_id=$(docker create \
        --platform linux/arm64 \
        --user 0:0 \
        --security-opt no-new-privileges:true \
        --cap-drop ALL \
        --entrypoint /bin/sh \
        "$image" \
        -eu -c '
            repository="$1"
            package="$2"
            version="$3"

            test "$(apk --print-arch)" = aarch64

            mkdir -m 700 /evidence

            printf "%s\n" "$repository" \
                > /tmp/sec004-repositories

            apk \
                --repositories-file /tmp/sec004-repositories \
                update

            apk \
                --repositories-file /tmp/sec004-repositories \
                fetch \
                --output /evidence \
                "$package=$version"

            artifact="/evidence/$package-$version.apk"

            test -s "$artifact"

            apk verify "$artifact"

            cd /evidence
            sha256sum "$package-$version.apk" \
                > package.sha256

            printf "%s\n" "$repository" \
                > repository.txt

            apk --print-arch > architecture.txt
        ' sec004 "$repository" "$package" "$version") || exit 1

        [[ "$container_id" =~ ^[a-f0-9]{64}$ ]] || exit 1

        docker start -a "$container_id" || exit 1

        container_exit=$(docker inspect "$container_id" \
            --format '{{.State.ExitCode}}') || exit 1

        [[ "$container_exit" == "0" ]] || exit 1

        for evidence_file in \
            "$package-$version.apk" \
            package.sha256 \
            repository.txt \
            architecture.txt
        do
            docker cp \
                "$container_id:/evidence/$evidence_file" \
                "$output/$evidence_file" || exit 1

            test -f "$output/$evidence_file" || exit 1
            test ! -L "$output/$evidence_file" || exit 1
            test -s "$output/$evidence_file" || exit 1
            chmod 600 "$output/$evidence_file" || exit 1
        done
    ) || return 1

    test -s "$output/package.sha256" || return 1

    (
        cd "$output" || exit 1
        shasum -a 256 -c package.sha256 || exit 1
    ) || return 1

    printf '%s\n' "$image" > "$output/base-image.txt"

    echo "Package acquisition: PASS"
    echo "Package signature verification: PASS"
    echo "Repository snapshot verification: NOT ESTABLISHED"
    echo "Material input qualification: PENDING"
    echo "Execution authorization: FALSE"
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    main "$@"
fi
