import argparse
import platform
import re
import subprocess

GOVERNANCE_SCRIPTS = {
    "scripts/governance/generate.py",
    "scripts/governance/check_outputs.py",
    "scripts/governance/executive_dashboard.py",
    "scripts/governance/validate.py",
}

GOVERNANCE_DOCUMENT = re.compile(
    r"docs/00-program-governance/"
    r"(?:[A-Za-z0-9_-]+\.md|"
    r"assets/[A-Za-z0-9_-]+\.svg|"
    r"registers/[A-Za-z0-9_-]+\.csv|"
    r"registers/program\.json|"
    r"wbs-execution\.csv)"
)


def classify(paths):
    if not paths:
        return "full"

    for path in paths:
        if path in GOVERNANCE_SCRIPTS:
            continue
        if GOVERNANCE_DOCUMENT.fullmatch(path):
            continue
        return "full"

    return "governance-only"


def self_test():
    gov = "docs/00-program-governance/GOV-001-command-centre.md"
    cases = [
        ("Governance document", [gov], "governance-only"),
        ("Governance script", [
            "scripts/governance/generate.py"
        ], "governance-only"),
        ("Governance SVG", [
            "docs/00-program-governance/assets/exec-budget.svg"
        ], "governance-only"),
        ("Governance register", [
            "docs/00-program-governance/registers/wbs.csv"
        ], "governance-only"),
        ("Readable WBS", [
            "docs/00-program-governance/wbs-execution.md"
        ], "governance-only"),
        ("Generated WBS CSV", [
            "docs/00-program-governance/wbs-execution.csv"
        ], "governance-only"),
        ("WBS presentation correction", [
            gov,
            "docs/00-program-governance/wbs-execution.md",
            "docs/00-program-governance/wbs-execution.csv",
            "scripts/governance/generate.py",
            "scripts/governance/check_outputs.py",
            "scripts/governance/executive_dashboard.py",
        ], "governance-only"),
        ("Frontend dependency change", [
            "apps/customer-banking-ui/package-lock.json"
        ], "full"),
        ("Frontend workflow change", [
            ".github/workflows/customer-frontend-ci.yml"
        ], "full"),
        ("Governance and banking source", [
            gov,
            "services/ledger/application/main.py"
        ], "full"),
        ("Mixed change", [
            gov, "infra/build/python/Dockerfile"
        ], "full"),
        ("Workflow change", [
            ".github/workflows/engineering-ci.yml"
        ], "full"),
        ("Classifier change", [
            "scripts/engineering/ci/change-impact.py"
        ], "full"),
        ("Dependency change", [
            "scripts/governance/dependencies/requirements.txt"
        ], "full"),
        ("Unknown file", ["unknown.txt"], "full"),
        ("Empty change", [], "full"),
        ("Path traversal", [
            "docs/00-program-governance/../app.md"
        ], "full"),
        ("Unapproved executable", [
            "docs/00-program-governance/run.py"
        ], "full"),
        ("Renamed engineering file", [
            "services/reference-service/application/main.py",
            gov
        ], "full"),
    ]

    for name, paths, expected in cases:
        actual = classify(paths)
        if actual != expected:
            raise RuntimeError(
                "{}: expected {}, got {}".format(
                    name, expected, actual
                )
            )
        print("PASS: " + name)

    print("PASS: {}/{} classifier tests".format(
        len(cases), len(cases)
    ))



SEC004_PREFIXES = (
    "scripts/engineering/security/",
    "scripts/engineering/validation/",
    "scripts/engineering/ci/",
    "tests/unit/security/",
    "config/security/",
    "config/releases/",
    "infra/build/",
    "services/reference-service/",
)

SEC004_FILES = {
    ".github/workflows/engineering-ci.yml",
    ".github/workflows/patch-remediation.yml",
    "scripts/engineering/build-service.sh",
    "scripts/engineering/validate-image.sh",
    "scripts/governance/engineering_issues.py",
    "docs/00-program-governance/registers/wbs.csv",
    "docs/00-program-governance/registers/stage-gates.csv",
    "docs/00-program-governance/engineering-issues-register.csv",
}


def classify_sec004(paths):
    if not paths:
        return "required"

    for path in paths:
        if path in SEC004_FILES:
            return "required"
        if path.startswith(SEC004_PREFIXES):
            return "required"
        if path.startswith(".github/actions/"):
            return "required"
        if path.startswith("scripts/"):
            if path not in GOVERNANCE_SCRIPTS:
                return "required"
        if path.startswith(("infra/", "config/")):
            return "required"
        if path == "compose.yaml":
            return "required"

    return "not-required"


def self_test_sec004():
    cases = [
        ("Security planner",
         ["scripts/engineering/security/plan-issue-registration.mjs"],
         "required"),
        ("Security configuration",
         ["config/security/registration-targets.json"], "required"),
        ("Security tests",
         ["tests/unit/security/registration-preparer.test.mjs"],
         "required"),
        ("Self-managed configuration",
         ["config/security/self-managed-remediation.json"], "required"),
        ("Self-managed build",
         ["infra/build/self-managed/"], "required"),
        ("Self-managed security executors",
         ["scripts/engineering/security/build-self-managed-",
          "scripts/engineering/security/import-self-managed-"],
         "required"),
        ("CI disposition controls",
         ["config/security/ci-artifact-dispositions.json",
          "scripts/engineering/ci/validate-artifact-dispositions.mjs",
          ".github/workflows/engineering-ci.yml",
          ".github/workflows/self-managed-signing.yml",
          "scripts/engineering/ci/change-impact.py"], "required"),
        ("WBS input",
         ["docs/00-program-governance/registers/wbs.csv"], "required"),
        ("Stage gates",
         ["docs/00-program-governance/registers/stage-gates.csv"],
         "required"),
        ("Engineering issue register",
         ["docs/00-program-governance/engineering-issues-register.csv"],
         "required"),
        ("Governance registration implementation",
         ["scripts/governance/engineering_issues.py"], "required"),
        ("Release inventory",
         ["config/releases/images.json"], "required"),
        ("Reference service",
         ["services/reference-service/requirements.txt"], "required"),
        ("Build tooling",
         ["infra/build/postgresql/Dockerfile"], "required"),
        ("Workflow correction",
         [".github/workflows/engineering-ci.yml"], "required"),
        ("Patch workflow",
         [".github/workflows/patch-remediation.yml"], "required"),
        ("Classifier correction",
         ["scripts/engineering/ci/change-impact.py"], "required"),
        ("Shared action",
         [".github/actions/security/action.yml"], "required"),
        ("Compose dependency", ["compose.yaml"], "required"),
        ("Unrelated application",
         ["apps/customer-banking-ui/src/App.tsx"], "not-required"),
        ("Unrelated ledger source",
         ["services/ledger/application/main.py"], "not-required"),
        ("README", ["README.md"], "not-required"),
        ("Executive dashboard",
         ["docs/00-program-governance/GOV-001-command-centre.md"],
         "not-required"),
        ("Mixed changes",
         ["README.md", "config/security/vulnerability-policy.json"],
         "required"),
        ("Empty change inventory", [], "required"),
        ("Renamed security input",
         ["config/security/old.json", "README.md"], "required"),
        ("Infrastructure dependency",
         ["infra/compose/observability-backends.yaml"], "required"),
    ]

    for name, paths, expected in cases:
        actual = classify_sec004(paths)
        if actual != expected:
            raise RuntimeError(
                f"{name}: expected {expected}, got {actual}"
            )
        print("PASS: " + name)

    print(f"PASS: {len(cases)}/{len(cases)} SEC-004 impact tests")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--sec004", action="store_true")
    parser.add_argument("--sec004-capability", action="store_true")
    args = parser.parse_args()

    if args.sec004_capability:
        print("sec004-impact-v1")
        return


    if args.self_test:
        self_test()
        if args.sec004:
            self_test_sec004()
        return

    if not args.base:
        parser.error("--base is required")

    git = ["git"]
    if platform.system() == "Darwin":
        git = ["/usr/bin/arch", "-arm64", "/usr/bin/git"]

    result = subprocess.run(
        git + [
            "diff", "--no-renames",
            "--name-only", "-z",
            args.base, args.head, "--"
        ],
        check=True,
        stdout=subprocess.PIPE,
    )

    paths = [
        p.decode("utf-8")
        for p in result.stdout.split(b"\0")
        if p
    ]

    if args.sec004:
        print(classify_sec004(paths))
        return

    impact = classify(paths)

    if impact == "governance-only":
        for path in paths:
            for ref in (args.base, args.head):
                entry = subprocess.run(
                    git + ["ls-tree", "-z", ref, "--", path],
                    check=True,
                    stdout=subprocess.PIPE,
                ).stdout

                if entry and not entry.startswith(b"100644 blob "):
                    impact = "full"

    print(impact)


if __name__ == "__main__":
    main()
