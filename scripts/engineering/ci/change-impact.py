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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        self_test()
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
