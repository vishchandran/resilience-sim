#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../../.."

ROOT="$PWD"
SECURITY="$ROOT/scripts/engineering/security"
EVIDENCE="$ROOT/security-reports"
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$$"
RUN="$EVIDENCE/runs/$RUN_ID"

mkdir -p "$RUN"

LOCK="$ROOT/security-reports/.remediation-lock"

if ! mkdir "$LOCK" 2>/dev/null; then
  echo "BLOCKED: Another remediation execution holds the lock"
  exit 75
fi

CACHE=""
WORKTREE=""

cleanup() {
  local result=$?
  local cleanup_failed=0

  trap - EXIT
  set +e

  cd "$ROOT"

  if [[ -n "$WORKTREE" ]]; then
    if [[ -d "$WORKTREE" ]]; then
      git worktree remove --force "$WORKTREE" ||
        cleanup_failed=1
    fi
  fi

  for image in reference-service python-runtime validation-probe postgresql
  do
    for variant in baseline candidate
    do
      local tag="resilience-sim/$image:$RUN_ID-$variant"

      if docker image inspect "$tag" >/dev/null 2>&1; then
        docker image rm "$tag" >/dev/null 2>&1 ||
          cleanup_failed=1
      fi
    done
  done

  if [[ -n "$CACHE" ]]; then
    rm -rf "$CACHE" || cleanup_failed=1
  fi


  if [[ "$cleanup_failed" -ne 0 ]]; then
    echo "ERROR: Temporary resource cleanup incomplete"
    result=1
  fi

  if [[ "$result" -eq 0 && "${SEC004_OPERATIONAL_MODE:-legacy}" == "legacy" ]]; then
    node --input-type=module - "$RUN" <<'JS'
import fs from 'node:fs';

const path =
  `${process.argv[2]}/eligibility-evidence.json`;

const evidence = JSON.parse(
  fs.readFileSync(path, 'utf8')
);

evidence.executionCleanup = 'PASS';

fs.writeFileSync(
  path,
  JSON.stringify(evidence, null, 2) + '\n'
);
JS

    if [[ "$?" -ne 0 ]]; then
      result=1
    else
      if grep -q '"decision": "PROPOSE_REBUILD"' \
        "$RUN/lifecycle-comparison.json"
      then
        echo "Rebuild recommendation retained for review"
      else
        node "$SECURITY/remediation-eligibility.mjs" \
          "$RUN/eligibility-evidence.json" \
          "$RUN/remediation-eligibility.json" ||
          result=1
      fi
    fi
  fi

  if [[ "$result" -eq 0 && "${SEC004_OPERATIONAL_MODE:-legacy}" == "legacy" ]]; then
    node "$SECURITY/reconcile-rebuild-completion.mjs" "$RUN" || result=1
  fi

  if [[ "$result" -eq 0 && "${SEC004_OPERATIONAL_MODE:-legacy}" == "legacy" ]]; then
    node --input-type=module - "$RUN" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const directory = process.argv[2];

const eligibility = JSON.parse(fs.readFileSync(
  `${directory}/remediation-eligibility.json`, 'utf8'
));

assert.notEqual(eligibility.decision, 'VALIDATION_FAILED');
assert.equal(eligibility.publicationAuthorized, false);
assert.equal(eligibility.issueClosureAuthorized, false);

const result = {
  schema_version: 1,
  execution: 'PASS',
  completed_at: new Date().toISOString(),
  decision: eligibility.decision,
  executionCleanup: 'PASS',
  prEligible: eligibility.prAuthorized === true,
  writeAuthorized: false,
  publicationAuthorized: false,
  issueClosureAuthorized: false
};

fs.writeFileSync(
  `${directory}/execution-completion.json`,
  JSON.stringify(result, null, 2) + '\n'
);

console.log(JSON.stringify(result, null, 2));
JS

    if [[ "$?" -ne 0 ]]; then
      result=1
    fi
  fi

  rm -f "$LOCK/owner" || result=1
  rmdir "$LOCK" || result=1

  if [[ "${SEC004_OPERATIONAL_MODE:-legacy}" == "qualify" &&
        "$result" -eq 0 ]]; then

    node --input-type=module - "$RUN" <<'QUALIFICATION_CLEANUP_JS'
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';

const directory = process.argv[2];

const file = path.join(
  directory, 'locked-build/build-execution.json'
);

const record = JSON.parse(fs.readFileSync(file, 'utf8'));

assert.equal(record.buildExecution, 'PASS');
assert.equal(record.cleanupVerification, 'PENDING');

for (const key of [
  'prAuthorized',
  'mergeAuthorized',
  'publicationAuthorized',
  'deploymentAuthorized',
  'issueClosureAuthorized'
]) {
  assert.equal(record[key], false, key);
}

record.cleanupVerification = 'PASS';

fs.writeFileSync(
  file,
  JSON.stringify(record, null, 2) + '\n'
);

console.log('PASS: Qualification cleanup completed');
QUALIFICATION_CLEANUP_JS

    if [[ "$?" -ne 0 ]]; then
      result=1
    fi
  fi

  if [[ "$result" -ne 0 ]]; then
    rm -f "$RUN/execution-completion.json"

    node --input-type=module - "$RUN" "$result" <<'JS'
import fs from 'node:fs';

const directory = process.argv[2];

const result = {
  schema_version: 1,
  decision: 'VALIDATION_FAILED',
  exitCode: Number(process.argv[3]),
  prAuthorized: false,
  publicationAuthorized: false,
  issueClosureAuthorized: false
};

fs.writeFileSync(
  `${directory}/final-decision.json`,
  JSON.stringify(result, null, 2) + '\n'
);

console.log(JSON.stringify(result, null, 2));
JS

    rm -f "$RUN/remediation-eligibility.json"

    echo "FAILED: Remediation execution"
    echo "Evidence: $RUN"
  fi

  exit "$result"
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

printf '%s\\n' "$$" > "$LOCK/owner"

CACHE=$(mktemp -d "${TMPDIR:-/tmp}/sec004-db.XXXXXX")


echo "=== SEC-004 remediation execution: $RUN_ID ==="

echo "=== Operational automation activation boundary ==="

case "${SEC004_OPERATIONAL_MODE:-legacy}" in
  legacy)
    echo "Existing approved remediation lifecycle retained"
    ;;
  prepare)
    echo "Preparation-only execution; runtime builds prohibited"
    ;;
  qualify)
    echo "Explicit engineering qualification mode"
    echo "Repository writes and publication prohibited"
    ;;
  controlled)
    echo "HOLD: Operational execution authorization not integrated"
    echo "No assessment or runtime builds permitted in controlled mode"
    exit 78
    ;;
  *)
    echo "BLOCKED: Invalid SEC004 operational execution mode"
    exit 78
    ;;
esac

echo "=== Stage 1: Initialize vulnerability database ==="

bash "$SECURITY/prepare-scan-db.sh" "$CACHE" \
  > "$RUN/database.log" 2>&1

cp "$CACHE/snapshot.json" "$RUN/database-snapshot.json"

export SECURITY_SCAN_DB="$CACHE"

node "$SECURITY/verify-scan-db.mjs" "$CACHE"

echo "=== Stage 2: Discover available patches ==="

node "$SECURITY/discover-patches.mjs" \
  "$EVIDENCE/patch-discovery.json" \
  > "$RUN/discovery.log" 2>&1

cp "$EVIDENCE/patch-discovery.json" "$RUN/"

echo "PASS: Patch discovery"

if [[ "${SEC004_OPERATIONAL_MODE:-legacy}" == "prepare" || "${SEC004_OPERATIONAL_MODE:-legacy}" == "qualify" ]]; then
  echo "=== Preparation-only published image assessment ==="

  bash "$SECURITY/scan-published.sh" "$RUN/published"

  node "$SECURITY/report-operational-remediation.mjs" \
    "$RUN/patch-discovery.json" \
    "$RUN/published" \
    "$RUN/operational-remediation-plan.json" \
    WORKFLOW_PLANNING

  echo "=== Assess affected official upstream images ==="

  node "$SECURITY/assess-remediation.mjs" \
    --official-only \
    "$RUN/operational-remediation-plan.json" \
    > "$RUN/official-assessment.log" 2>&1

  cp "$EVIDENCE/official-image-assessment.json" "$RUN/"

  node "$SECURITY/verify-scan-db.mjs" "$CACHE"

  echo "=== Route operational remediation strategy ==="

  node --input-type=module - "$RUN" "$SECURITY" <<'ROUTING_JS'
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";

const [run, security] = process.argv.slice(2);

const { routeRemediationPreparation } = await import(
  pathToFileURL(path.resolve(
    security, "select-remediation.mjs"
  )).href
);

const read = name => JSON.parse(
  fs.readFileSync(path.join(run, name), "utf8")
);

const result = routeRemediationPreparation(
  read("operational-remediation-plan.json"),
  read("official-image-assessment.json")
);

for (const key of [
  "executionAuthorized",
  "rebuildAuthorized",
  "prAuthorized",
  "mergeAuthorized",
  "publicationAuthorized",
  "deploymentAuthorized",
  "issueClosureAuthorized"
]) {
  assert.equal(result[key], false, key);
}

fs.writeFileSync(
  path.join(run, "remediation-strategy.json"),
  JSON.stringify(result, null, 2) + "\n",
  { flag: "wx" }
);

console.log(JSON.stringify(result, null, 2));
ROUTING_JS

  echo "=== Determine package preparation eligibility ==="

  PACKAGE_ROUTE=$(node --input-type=module - "$RUN" <<'PACKAGE_JS'
import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";

const run = process.argv[2];

const read = name => JSON.parse(
  fs.readFileSync(path.join(run, name), "utf8")
);

const strategy = read("remediation-strategy.json");
const plan = read("operational-remediation-plan.json");

assert.equal(strategy.schema_version, 1);
assert.equal(strategy.rebuildAuthorized, false);
assert.equal(strategy.prAuthorized, false);
assert.equal(strategy.publicationAuthorized, false);

let route = "SKIP";

if (strategy.decision === "PREPARATION_ROUTED") {
  const candidates = strategy.candidates;

  if (candidates.some(item =>
      item.route === "ASSESS_PACKAGE_REBUILD")) {

    if (candidates.length !== 1 ||
        plan.plan.packageCandidates.length !== 1 ||
        plan.coverageComplete !== true ||
        plan.plan.unresolved.length !== 0) {
      route = "HOLD";
    } else {
      route = "PREPARE";
    }
  }
}

console.log(route);
PACKAGE_JS
  )

  case "$PACKAGE_ROUTE" in
    PREPARE)
      echo "Package preparation required"

      PACKAGE_REPOSITORY="${SEC004_PACKAGE_REPOSITORY:-}"

      if [[ -z "$PACKAGE_REPOSITORY" ]]; then
        echo "HOLD: Verified package repository not configured"
      else
        bash "$SECURITY/prepare-package-remediation.sh" \
          "$RUN/operational-remediation-plan.json" \
          "$PACKAGE_REPOSITORY" \
          "$RUN/package-preparation"

        echo "PASS: Package preparation completed"
      fi
      ;;
    SKIP)
      echo "Package preparation not required"
      ;;
    HOLD)
      echo "HOLD: Package candidate scope requires review"
      ;;
    *)
      echo "ERROR: Invalid package preparation route"
      exit 78
      ;;
  esac

  if [[ "${SEC004_OPERATIONAL_MODE:-legacy}" == "qualify" ]]; then
    if [[ "$PACKAGE_ROUTE" != "PREPARE" ||
          ! -s "$RUN/package-preparation/package-lock.json" ]]; then
      echo "HOLD: No verified package candidate available for qualification"
      exit 78
    fi

    echo "=== Execute affected-image engineering builds ==="

    bash "$SECURITY/build-locked-candidates.sh" \
      "$RUN/package-preparation" \
      "$RUN/locked-build" \
      "$RUN_ID"

    echo "PASS: Affected-image builds and smoke validation"

    echo "=== Execute candidate security qualification ==="

    bash "$SECURITY/qualify-locked-candidates.sh" \
      "$RUN/locked-build" \
      "$RUN/published" \
      "$RUN/locked-security"

    echo "PASS: Candidate security qualification"

    echo "=== Verify targeted vulnerability resolution ==="

    node "$SECURITY/verify-qualification-targets.mjs" \
      "$RUN/operational-remediation-plan.json" \
      "$RUN/package-preparation/package-lock.json" \
      "$RUN/locked-build/build-execution.json" \
      "$RUN/locked-security"

    echo "PASS: Targeted vulnerability verification"

    echo "=== Execute candidate-bound functional regression ==="

    bash "$SECURITY/qualify-locked-functional.sh" \
      "$RUN/locked-build/build-execution.json" \
      "$RUN/locked-security/target-verification.json" \
      "$RUN/locked-functional"

    echo "PASS: Candidate-bound SQLite functional regression"
    echo "=== Execute existing application regression ==="

    PYTHON_CANDIDATE=$(node --input-type=module - \
      "$RUN/locked-build/build-execution.json" <<'CANDIDATE_JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const build = JSON.parse(fs.readFileSync(process.argv[2]));
const images = build.images.filter(
  item => item.component === 'python-runtime'
);

assert.equal(images.length, 1);
assert.match(images[0].identity, /^sha256:[a-f0-9]{64}$/);
console.log(images[0].identity);
CANDIDATE_JS
    )

    echo "=== Materialize PostgreSQL regression dependency ==="

    POSTGRES_TAG="resilience-sim/postgresql:$RUN_ID-baseline"

    if docker image inspect "$POSTGRES_TAG" >/dev/null 2>&1; then
      echo "BLOCKED: Regression dependency tag already exists"
      exit 76
    fi

    docker buildx build \
      --platform linux/arm64 \
      --load \
      --tag "$POSTGRES_TAG" \
      infra/build/postgresql \
      > "$RUN/postgresql-regression-build.log" 2>&1

    echo "=== Scan PostgreSQL regression dependency ==="

    mkdir -p "$RUN/regression-dependencies"

    POSTGRES_ID=$(docker image inspect "$POSTGRES_TAG" \
      --format '{{.Id}}')

    test "$(docker image inspect "$POSTGRES_ID" \
      --format '{{.Id}} {{.Os}}/{{.Architecture}}')" \
      = "$POSTGRES_ID linux/arm64"

    node "$SECURITY/verify-scan-db.mjs" "$CACHE"

    POSTGRES_GATE=0

    bash "$SECURITY/release-gate.sh" \
      "$POSTGRES_ID" \
      "$RUN/regression-dependencies/postgresql.json" \
      > "$RUN/regression-dependencies/postgresql-scan.log" 2>&1 \
      || POSTGRES_GATE=$?

    node --input-type=module - \
      "$RUN/regression-dependencies/postgresql.json" \
      "$POSTGRES_ID" "$POSTGRES_GATE" <<'POSTGRES_SCAN_JS'
import fs from "node:fs";
import assert from "node:assert/strict";

const [file, identity, gate] = process.argv.slice(2);
const report = JSON.parse(fs.readFileSync(file, "utf8"));

assert.equal(report.SchemaVersion, 2);
assert.equal(report.Metadata?.ImageID, identity);
assert.ok(Array.isArray(report.Results));

const findings = report.Results.reduce(
  (total, item) => total + (item.Vulnerabilities || []).length,
  0
);

assert.equal(Number(gate), findings ? 1 : 0);
assert.equal(findings, 0, "PostgreSQL security qualification failed");

console.log("PASS: PostgreSQL regression dependency security scan");
POSTGRES_SCAN_JS

    node "$SECURITY/verify-scan-db.mjs" "$CACHE"

    SEC004_PYTHON_CANDIDATE="$PYTHON_CANDIDATE" \
    POSTGRES_VALIDATION_IMAGE="$POSTGRES_TAG" \
      bash "$SECURITY/run-functional-regression.sh" \
        "$ROOT" "$RUN/application-functional.log"

    echo "PASS: Existing application regression"

    node "$SECURITY/verify-scan-db.mjs" "$CACHE"

    echo "Scoped functional qualification completed"
    echo "Enterprise capacity and recovery qualification: PENDING"
    echo "PR authorization: FALSE"
    echo "Evidence: $RUN"
    exit 0
  fi

  echo "Preparation strategy retained for qualification"
  echo "Runtime builds: ZERO"
  echo "PR authorization: FALSE"
  echo "Evidence: $RUN"
  exit 0
fi

echo "=== Stage 3: Assess candidate images ==="

node "$SECURITY/assess-remediation.mjs" \
  > "$RUN/assessment.log" 2>&1

cp "$EVIDENCE/remediation-assessment.json" "$RUN/"

echo "PASS: Candidate assessment"

echo "=== Stage 4: Preliminary remediation decisions ==="

node "$SECURITY/decide-remediation.mjs"

cp "$EVIDENCE/remediation-decisions.json" "$RUN/"

echo "=== Stage 5: Generate configuration proposals ==="

node "$SECURITY/propose-remediation.mjs"

cp "$EVIDENCE/remediation-proposals.json" "$RUN/"

PROPOSALS=$(node --input-type=module -e '
import fs from "node:fs";
const data = JSON.parse(fs.readFileSync(
  "security-reports/remediation-proposals.json", "utf8"
));
console.log(data.proposals.length);
')

echo "Configuration proposals: $PROPOSALS"

echo "=== Scan published immutable images ==="

bash "$SECURITY/scan-published.sh" "$RUN/published"

echo "=== Operational remediation planning ==="

node "$SECURITY/report-operational-remediation.mjs" \
  "$RUN/patch-discovery.json" \
  "$RUN/published" \
  "$RUN/operational-remediation-plan.json" \
  WORKFLOW_PLANNING

echo "Operational plan retained for controlled review"

echo "=== Stage 6: Isolated build workspace ==="

WORKTREE=$(mktemp -d "${TMPDIR:-/tmp}/sec004-build.XXXXXX")
rmdir "$WORKTREE"

git worktree add --detach "$WORKTREE" HEAD

mkdir -p "$RUN/regression"

reuse_unchanged_candidate() {
  local component="$1"
  local variant="$2"

  [[ "$variant" == "candidate" ]] || return 1

  # Dockerfile equality alone cannot establish package identity.
  # Preserve legacy regression until verified material-input
  # reuse is integrated into the controlled execution path.
  [[ "${SEC004_OPERATIONAL_MODE:-legacy}" == "controlled" ]] || return 1

  local decision
  decision=$(node --input-type=module - \
    "$RUN/affected-build-plan.json" "$component" <<'JS'
import fs from "node:fs";
import assert from "node:assert/strict";

const plan = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const component = process.argv[3];
assert.equal(plan.schema_version, 1);
assert.equal(plan.platform, "linux/arm64");
const rebuild = plan.rebuild.includes(component);
const retain = plan.retain.includes(component);
assert.notEqual(rebuild, retain);
console.log(retain ? "REUSE" : "BUILD");
JS
  ) || exit 76

  [[ "$decision" == "REUSE" ]] || return 1

  local baseline="resilience-sim/$component:$RUN_ID-baseline"
  local candidate="resilience-sim/$component:$RUN_ID-candidate"
  local identity

  identity=$(docker image inspect "$baseline" \
    --format '{{.Id}} {{.Os}}/{{.Architecture}}') || exit 76

  [[ "$identity" == sha256:*" linux/arm64" ]] || exit 76

  docker tag "$baseline" "$candidate" || exit 76

  [[ "$(docker image inspect "$candidate" \
    --format '{{.Id}} {{.Os}}/{{.Architecture}}')" == "$identity" ]] \
    || exit 76

  printf "REUSED_UNCHANGED_BASELINE %s\n" "$identity" \
    > "$RUN/regression/$component-candidate-build.log" || exit 76

  echo "Reused unchanged baseline: $component"
  return 0
}

build_images() {
  local variant="$1"

  if ! reuse_unchanged_candidate "reference-service" "$variant"; then
    echo "Building reference service: $variant"

    docker buildx build \
      --no-cache \
      --platform linux/arm64 \
      --file infra/build/python/Dockerfile \
      --build-context bootstrap=infra/build/python/dependencies \
      --tag "resilience-sim/reference-service:$RUN_ID-$variant" \
      --load services/reference-service \
      > "$RUN/regression/reference-service-$variant-build.log" 2>&1
  fi

  bash scripts/engineering/validate-image.sh \
    "resilience-sim/reference-service:$RUN_ID-$variant"

  if ! reuse_unchanged_candidate "python-runtime" "$variant"; then
    echo "Building Python runtime: $variant"

    docker buildx build \
      --no-cache \
      --platform linux/arm64 \
      --load \
      -t "resilience-sim/python-runtime:$RUN_ID-$variant" \
      infra/build/python-runtime \
      > "$RUN/regression/python-runtime-$variant-build.log" 2>&1
  fi

  docker run --rm \
    --network none \
    --read-only \
    --cap-drop ALL \
    --security-opt no-new-privileges:true \
    --entrypoint python \
    "resilience-sim/python-runtime:$RUN_ID-$variant" \
    -c 'import platform; assert platform.machine() == "aarch64"; print("PASS: Python runtime execution")'

  if ! reuse_unchanged_candidate "validation-probe" "$variant"; then
    echo "Building validation probe: $variant"

    docker buildx build \
      --no-cache \
      --platform linux/arm64 \
      --load \
      -t "resilience-sim/validation-probe:$RUN_ID-$variant" \
      infra/build/validation \
      > "$RUN/regression/validation-probe-$variant-build.log" 2>&1
  fi

  docker run --rm \
    --network none \
    --read-only \
    --cap-drop ALL \
    --security-opt no-new-privileges:true \
    --entrypoint /bin/sh \
    "resilience-sim/validation-probe:$RUN_ID-$variant" \
    -ec 'test "$(uname -m)" = aarch64; echo "PASS: Validation probe execution"'

  if ! reuse_unchanged_candidate "postgresql" "$variant"; then
    echo "Building managed PostgreSQL: $variant"

    docker buildx build \
      --no-cache \
      --platform linux/arm64 \
      --load \
      -t "resilience-sim/postgresql:$RUN_ID-$variant" \
      infra/build/postgresql \
      > "$RUN/regression/postgresql-$variant-build.log" 2>&1
  fi

  test "$(docker image inspect \
    "resilience-sim/postgresql:$RUN_ID-$variant" \
    --format '{{.Architecture}}')" = "arm64"

  docker run --rm \
    --network none \
    --entrypoint /bin/sh \
    "resilience-sim/postgresql:$RUN_ID-$variant" \
    -ec '
      test "$(command -v gosu)" = /usr/bin/gosu
      apk info --who-owns /usr/bin/gosu
      test "$(gosu postgres id -u)" = 70
      postgres --version
      test "$POSTGRES_HOST_AUTH_METHOD" = scram-sha-256
      echo "PASS: Managed PostgreSQL runtime"
    '

}

scan_images() {
  local variant="$1"

  for image in reference-service python-runtime validation-probe postgresql
  do
    echo "Scanning $image: $variant"

    local report="$RUN/regression/$image-$variant.json"
    local gate_exit=0

    rm -f "$report"

    bash "$SECURITY/release-gate.sh" \
      "resilience-sim/$image:$RUN_ID-$variant" \
      "$report" \
      > "$RUN/regression/$image-$variant-scan.log" 2>&1 \
      || gate_exit=$?

    node "$SECURITY/evaluate-scan.mjs" \
      engineering "$report" \
      > "$RUN/regression/$image-$variant-evaluation.log"

    node --input-type=module - "$report" "$gate_exit" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const report = JSON.parse(fs.readFileSync(
  process.argv[2], 'utf8'
));

assert.equal(report.SchemaVersion, 2);
assert.equal(report.ArtifactType, 'container_image');
assert.ok(report.Results.length > 0);

const count = report.Results.reduce(
  (total, target) =>
    total + (target.Vulnerabilities || []).length, 0
);

assert.equal(Number(process.argv[3]), count ? 1 : 0);

console.log(`Findings: ${count}`);
console.log(`Publication: ${count ? 'BLOCKED' : 'PASS'}`);
JS
  done
}

cd "$WORKTREE"

echo "=== Stage 7: Build and scan baseline images ==="

build_images baseline
scan_images baseline

POSTGRES_VALIDATION_IMAGE="resilience-sim/postgresql:$RUN_ID-baseline" \
bash "$SECURITY/run-functional-regression.sh" \
  "$WORKTREE" \
  "$RUN/regression/baseline-functional.log"


echo "=== Stage 8: Apply candidate configuration ==="

node --input-type=module - \
  "$RUN/remediation-proposals.json" <<'JS'
import fs from 'node:fs';
import assert from 'node:assert/strict';

const report = JSON.parse(fs.readFileSync(
  process.argv[2], 'utf8'
));

const allowed = new Set([
  'config/security/base-images.json',
  'infra/build/python/Dockerfile',
  'infra/build/python-runtime/Dockerfile',
  'infra/build/validation/Dockerfile',
  'infra/build/postgresql/Dockerfile'
]);

for (const proposal of report.proposals) {
  assert.equal(proposal.publicationAuthorized, false);
  assert.equal(proposal.issueClosureAuthorized, false);
  assert.equal(proposal.humanApprovalRequired, true);

  for (const change of proposal.changes) {
    assert.ok(allowed.has(change.path));
    assert.match(change.proposed, /@sha256:[a-f0-9]{64}$/);

    const source = fs.readFileSync(change.path, 'utf8');

    assert.equal(
      source.split(change.current).length - 1, 1
    );

    fs.writeFileSync(
      change.path,
      source.replace(change.current, change.proposed)
    );

    console.log(`Updated: ${change.path}`);
  }
}
JS

node scripts/engineering/validation/base-images.mjs

echo "=== Determine affected candidate build scope ==="

node --input-type=module - "$RUN" "$ROOT" <<'JS'
import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";

const run = process.argv[2];
const root = process.argv[3];

const { planAffectedBuilds } = await import(
  pathToFileURL(path.join(root,
    "scripts/engineering/security/plan-affected-builds.mjs")).href
);

const mapping = {
  "infra/build/python/Dockerfile": "reference-service",
  "infra/build/python-runtime/Dockerfile": "python-runtime",
  "infra/build/validation/Dockerfile": "validation-probe",
  "infra/build/postgresql/Dockerfile": "postgresql"
};

const affected = new Set();

for (const [file, component] of Object.entries(mapping)) {
  const baseline = fs.readFileSync(path.join(root, file));
  const candidate = fs.readFileSync(file);
  if (!baseline.equals(candidate)) affected.add(component);
}

const plan = planAffectedBuilds({
  schema_version: 1,
  platform: "linux/arm64",
  components: Object.values(mapping).map(name => ({
    name,
    buildDependencies: [],
    regressionChecks: ["full-functional-regression"]
  })),
  affected: [...affected]
});

assert.equal(plan.executionAuthorized, false);
assert.equal(plan.publicationAuthorized, false);

fs.writeFileSync(
  path.join(run, "affected-build-plan.json"),
  JSON.stringify(plan, null, 2) + "\n"
);

console.log(JSON.stringify(plan, null, 2));
JS

echo "=== Stage 9: Build and scan candidate images ==="

build_images candidate
scan_images candidate

POSTGRES_VALIDATION_IMAGE="resilience-sim/postgresql:$RUN_ID-candidate" \
bash "$SECURITY/run-functional-regression.sh" \
  "$WORKTREE" \
  "$RUN/regression/candidate-functional.log"


git diff --check

git diff > "$RUN/candidate.patch"

cd "$ROOT"

echo "=== Stage 10: Final runtime comparison ==="

node --input-type=module - "$RUN" <<'JS'
import fs from 'node:fs';

import {
  compare,
  decide
} from './scripts/engineering/security/compare-runtime.mjs';

const directory = process.argv[2];

const results = [];

for (const image of [
  'reference-service',
  'python-runtime',
  'validation-probe',
  'postgresql'
]) {
  const baseline = JSON.parse(fs.readFileSync(
    `${directory}/regression/${image}-baseline.json`,
    'utf8'
  ));

  const candidate = JSON.parse(fs.readFileSync(
    `${directory}/regression/${image}-candidate.json`,
    'utf8'
  ));

  results.push(compare(image, baseline, candidate));
}

const result = {
  schema_version: 1,
  results,
  decision: decide(results),
  runtimeValidation: 'PASS',
  fullFunctionalRegressionRequired: true,
  humanApprovalRequired: true,
  prAuthorized: false,
  publicationAuthorized: false,
  issueClosureAuthorized: false
};

fs.writeFileSync(
  `${directory}/final-decision.json`,
  JSON.stringify(result, null, 2) + '\n'
);

console.log(JSON.stringify(result, null, 2));
JS

node "$SECURITY/verify-scan-db.mjs" "$CACHE"

git diff --exit-code -- \
  config/security/base-images.json \
  config/releases/ \
  infra/build/python/Dockerfile \
  infra/build/python-runtime/Dockerfile \
  infra/build/validation/Dockerfile \
  infra/build/postgresql/Dockerfile

echo "PASS: Approved configuration unchanged"

echo "=== Final lifecycle comparison ==="

node "$SECURITY/finalize-remediation.mjs" "$RUN"

node "$SECURITY/verify-scan-db.mjs" "$CACHE"

node --input-type=module - "$RUN" <<'JS'
import fs from 'node:fs';

const path =
  `${process.argv[2]}/eligibility-evidence.json`;

const evidence = JSON.parse(
  fs.readFileSync(path, 'utf8')
);

evidence.databaseValidation = 'PASS';
evidence.configurationValidation = 'PASS';

fs.writeFileSync(
  path,
  JSON.stringify(evidence, null, 2) + '\n'
);
JS

echo "Evidence: $RUN"
echo "PASS: Remediation execution completed"
