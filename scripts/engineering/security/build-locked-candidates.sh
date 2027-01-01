#!/usr/bin/env bash
set -Eeuo pipefail

SECURITY="$(cd "$(dirname "$0")" && pwd -P)"
ROOT="$(cd "$SECURITY/../../.." && pwd -P)"

[[ $# -eq 3 ]] || exit 64

PREPARATION="$1"
OUTPUT="$2"
RUN_ID="$3"

[[ "$RUN_ID" =~ ^[0-9]{8}T[0-9]{6}Z-[0-9]+$ ]] || exit 64

[[ "${SEC004_OPERATIONAL_MODE:-}" == "qualify" ]] || {
    echo "BLOCKED: Explicit engineering qualification mode required"
    exit 78
}

[[ ! -e "$OUTPUT" ]] || exit 65

test -f "$PREPARATION/package-lock.json"
test -d "$PREPARATION/acquisition"

mkdir -m 700 "$OUTPUT"

OUTPUT="$(cd "$OUTPUT" && pwd -P)"
PREPARATION="$(cd "$PREPARATION" && pwd -P)"

cd "$ROOT"

echo "=== Regenerate verified candidate definitions ==="

node "$SECURITY/prepare-locked-build.mjs" \
    "$PREPARATION/package-lock.json" \
    "$PREPARATION/acquisition" \
    "$ROOT" \
    "$OUTPUT/definitions" \
    > "$OUTPUT/preparation.log"

DEFINITIONS="$OUTPUT/definitions"

COMPONENTS=$(node --input-type=module - \
    "$DEFINITIONS/build-preparation.json" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const result = JSON.parse(
  fs.readFileSync(process.argv[2], 'utf8')
);

assert.equal(result.schema_version, 1);
assert.equal(result.platform, 'linux/arm64');
assert.equal(result.strategy, 'PACKAGE_REBUILD');
assert.equal(result.packageBytesVerified, true);
assert.equal(result.offlinePackageInstallation, true);
assert.equal(result.runtimeQualificationRequired, true);

for (const key of [
  'rebuildAuthorized',
  'prAuthorized',
  'publicationAuthorized',
  'deploymentAuthorized',
  'issueClosureAuthorized'
]) {
  assert.equal(result[key], false, key);
}

assert.ok(result.candidates.length > 0);

for (const candidate of result.candidates) {
  assert.ok([
    'python-runtime',
    'reference-service'
  ].includes(candidate.component));

  assert.equal(
    candidate.filename,
    `${candidate.component}.Dockerfile`
  );

  console.log(candidate.component);
}
JS
)

test -n "$COMPONENTS"

while IFS= read -r component; do

    TAG="resilience-sim/$component:$RUN_ID-candidate"

    if docker image inspect "$TAG" >/dev/null 2>&1; then
        echo "BLOCKED: Candidate tag already exists: $TAG"
        exit 76
    fi

    echo "=== Build affected component: $component ==="

    case "$component" in
        python-runtime)
            docker buildx build \
                --no-cache \
                --platform linux/arm64 \
                --file "$DEFINITIONS/python-runtime.Dockerfile" \
                --build-context "sec004_packages=$DEFINITIONS/packages" \
                --tag "$TAG" \
                --load \
                "$ROOT/infra/build/python-runtime" \
                > "$OUTPUT/$component-build.log" 2>&1
            ;;

        reference-service)
            docker buildx build \
                --no-cache \
                --platform linux/arm64 \
                --file "$DEFINITIONS/reference-service.Dockerfile" \
                --build-context "sec004_packages=$DEFINITIONS/packages" \
                --build-context "bootstrap=$ROOT/infra/build/python/dependencies" \
                --tag "$TAG" \
                --load \
                "$ROOT/services/reference-service" \
                > "$OUTPUT/$component-build.log" 2>&1
            ;;

        *)
            echo "BLOCKED: Unsupported build component"
            exit 78
            ;;
    esac

    IDENTITY=$(docker image inspect "$TAG" \
        --format '{{.Id}} {{.Os}}/{{.Architecture}}')

    [[ "$IDENTITY" =~ ^sha256:[a-f0-9]{64}\ linux/arm64$ ]] \
        || exit 76

    printf '%s\n' "$IDENTITY" \
        > "$OUTPUT/$component-image-identity.txt"

    echo "PASS: Candidate built: $component"
    echo "Image identity: $IDENTITY"

    echo "=== Verify installed package version ==="

    PACKAGE=$(node --input-type=module - \
        "$PREPARATION/package-lock.json" <<'JS'
import fs from 'node:fs';
const lock = JSON.parse(
  fs.readFileSync(process.argv[2], 'utf8')
);
console.log(lock.packages[0].name);
JS
)

    VERSION=$(node --input-type=module - \
        "$PREPARATION/package-lock.json" <<'JS'
import fs from 'node:fs';
const lock = JSON.parse(
  fs.readFileSync(process.argv[2], 'utf8')
);
console.log(lock.packages[0].version);
JS
)

    docker run --rm \
        --network none \
        --read-only \
        --cap-drop ALL \
        --security-opt no-new-privileges:true \
        --entrypoint /bin/sh \
        "$TAG" \
        -ec '
            test "$(uname -m)" = aarch64
            awk -v name="$1" -v version="$2" '\''BEGIN { RS=""; FS="\n"; matches=0 } { p=""; v=""; for (i=1; i<=NF; i++) { if ($i ~ /^P:/) p=substr($i,3); if ($i ~ /^V:/) v=substr($i,3); } if (p==name && v==version) matches++ } END { exit(matches==1 ? 0 : 1) }'\'' /lib/apk/db/installed
        ' sec004 "$PACKAGE" "$VERSION" \
        > "$OUTPUT/$component-package-validation.log" 2>&1

    echo "PASS: Installed package version verified"

    if [[ "$component" == "reference-service" ]]; then

        bash "$ROOT/scripts/engineering/validate-image.sh" \
            "$TAG" \
            > "$OUTPUT/$component-runtime-validation.log" 2>&1

    else

        docker run --rm \
            --network none \
            --read-only \
            --cap-drop ALL \
            --security-opt no-new-privileges:true \
            --entrypoint python \
            "$TAG" \
            -c 'import platform; assert platform.machine() == "aarch64"; print("PASS: Python runtime execution")' \
            > "$OUTPUT/$component-runtime-validation.log" 2>&1

    fi

    echo "PASS: Component runtime smoke validation"

done <<< "$COMPONENTS"

echo "=== Record build execution result ==="

node --input-type=module - "$OUTPUT" "$RUN_ID" <<'JS'
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';

const [output, runId] = process.argv.slice(2);

const preparation = JSON.parse(fs.readFileSync(
  path.join(output, 'definitions/build-preparation.json'),
  'utf8'
));

const images = preparation.candidates.map(candidate => {
  const component = candidate.component;

  const identity = fs.readFileSync(
    path.join(output, `${component}-image-identity.txt`),
    'utf8'
  ).trim();

  assert.match(
    identity,
    /^sha256:[a-f0-9]{64} linux\/arm64$/
  );

  return {
    component,
    tag: `resilience-sim/${component}:${runId}-candidate`,
    identity: identity.split(' ')[0],
    identityType: 'local-image-id',
    platform: 'linux/arm64',
    build: 'PASS',
    installedPackageValidation: 'PASS',
    runtimeSmokeValidation: 'PASS'
  };
});

const result = {
  schema_version: 1,
  platform: 'linux/arm64',
  mode: 'ENGINEERING_QUALIFICATION',
  runId,
  images,
  buildExecution: 'PASS',
  securityQualification: 'PENDING',
  fullFunctionalRegression: 'PENDING',
  integrationQualification: 'PENDING',
  capacityQualification: 'PENDING',
  recoveryQualification: 'PENDING',
  cleanupVerification: 'PENDING',
  repositorySnapshotVerified: false,
  durableAvailabilityVerified: false,
  licensingClearanceVerified: false,
  prAuthorized: false,
  mergeAuthorized: false,
  publicationAuthorized: false,
  deploymentAuthorized: false,
  issueClosureAuthorized: false
};

fs.writeFileSync(
  path.join(output, 'build-execution.json'),
  JSON.stringify(result, null, 2) + '\n',
  { flag: 'wx' }
);

console.log(JSON.stringify(result, null, 2));
JS

echo "PASS: Affected-image build execution"
echo "Full qualification: PENDING"
echo "PR authorization: FALSE"
echo "Publication authorization: FALSE"
