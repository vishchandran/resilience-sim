from pathlib import Path
from datetime import date
from html import escape
from collections import Counter, defaultdict
import csv
import json
import sys

from validate import validate

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "docs/00-program-governance"
BASE = GOV / "registers"
ASSETS = GOV / "assets"

if not validate(verbose=False):
    validate()
    sys.exit("Generation blocked: validation failed")

ASSETS.mkdir(exist_ok=True)

program = json.loads(
    (BASE / "program.json").read_text(encoding="utf-8")
)

def load(name):
    with (BASE / f"{name}.csv").open(
        encoding="utf-8", newline=""
    ) as f:
        return list(csv.DictReader(f))

names = [
    "wbs", "risks", "assumptions", "issues",
    "dependencies", "decisions", "changes",
    "artifacts", "traceability", "stage-gates",
    "exceptions"
]

data = {name: load(name) for name in names}

# Visual design system
NAVY = "#18344E"
SLATE = "#475569"
BLUE = "#4278AD"
GREEN = "#15803D"
AMBER = "#B45309"
RED = "#B91C1C"
GREY = "#64748B"
BORDER = "#CBD5E1"
BG = "#F8FAFC"
WHITE = "#FFFFFF"

def text(x, y, value, size=16, color=NAVY,
         weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" '
        f'font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">'
        f'{escape(str(value))}</text>'
    )

def rect(x, y, w, h, fill=WHITE,
         stroke=BORDER, radius=10):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" '
        f'height="{h}" rx="{radius}" '
        f'fill="{fill}" stroke="{stroke}"/>'
    )

def save_svg(name, width, height, elements, title):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{escape(title)}" '
        f'font-family="Arial, Helvetica, sans-serif">'
        f'<title>{escape(title)}</title>'
        + rect(0, 0, width, height, BG, BORDER, 14)
        + "".join(elements)
        + "</svg>\n"
    )
    path = ASSETS / name
    path.write_text(svg, encoding="utf-8")
    print(f"GENERATED: {name}")

def terminal(row):
    return row.get("status", "").lower() in {
        "closed", "resolved", "complete", "completed",
        "approved", "implemented", "validated",
        "conditional go", "cancelled"
    }

def open_items(name):
    return [r for r in data[name] if not terminal(r)]

# 1. Executive program health
rag = program["overall_rag"]
rag_color = {
    "GREEN": GREEN, "AMBER": AMBER, "RED": RED
}[rag]

elements = [
    text(24, 36, "Program health", 23, NAVY, 700),
    text(24, 65, program["reporting_date"], 15, GREY),
    rect(24, 86, 512, 76),
    text(42, 113, "Overall program RAG", 15, SLATE),
    text(42, 145, rag, 26, rag_color, 700)
]

items = [
    ("Current phase", program["current_phase"]),
    ("Previous gate", program["previous_gate"]),
    ("Next gate", program["next_gate"]),
    ("Engineering execution",
     "Authorized" if program["execution_authorized"]
     else "Not authorized"),
    ("Delivery baseline",
     "Established" if program["wbs_baselined"]
     else "Pending PLN-001")
]

for i, (label, value) in enumerate(items):
    y = 178 + i * 76
    elements.extend([
        rect(24, y, 512, 64),
        text(42, y + 23, label, 14, GREY),
        text(42, y + 47, value, 19, NAVY, 600)
    ])

save_svg(
    "program-health.svg", 560, 570,
    elements, "Executive program health"
)

# 2. Lifecycle roadmap
elements = [
    text(24, 38, "Program lifecycle", 23, NAVY, 700)
]

for i, phase in enumerate(program["lifecycle"]):
    y = 82 + i * 68
    status = phase["status"]
    color = {
        "Closed": GREEN, "Active": BLUE,
        "Pending": GREY
    }.get(status, GREY)

    if i < len(program["lifecycle"]) - 1:
        elements.append(
            f'<line x1="42" y1="{y}" x2="42" '
            f'y2="{y+68}" stroke="{BORDER}" '
            f'stroke-width="3"/>'
        )

    elements.extend([
        f'<circle cx="42" cy="{y}" r="15" '
        f'fill="{color}"/>',
        text(42, y+5, phase["phase"],
             13, WHITE, 700, "middle"),
        text(72, y-3, phase["name"], 19, NAVY, 600),
        text(72, y+20, status, 14, color, 600)
    ])

save_svg(
    "lifecycle-roadmap.svg", 560, 480,
    elements, "Program lifecycle roadmap"
)

# 3. Governance overview
risk_counts = Counter(
    r["existing_rating"] for r in open_items("risks")
)

unrated = sum(
    not r["inherent_score"] for r in open_items("risks")
)

tiles = [
    ("Risks", len(open_items("risks")),
     f'{risk_counts["High"]} existing High ratings', AMBER),
    ("Assumptions", len(open_items("assumptions")),
     "Validation outstanding", BLUE),
    ("Issues", len(open_items("issues")),
     "Registered open issues", GREY),
    ("Decisions", len(data["decisions"]),
     "Recorded decisions", BLUE),
    ("Dependencies",
     len(data["dependencies"])
     if program["wbs_baselined"] else "Pending",
     "Delivery relationships", GREY),
    ("Exceptions", len(data["exceptions"]),
     f'{len(open_items("exceptions"))} active or open', AMBER),
    ("Changes", len(data["changes"]),
     "Recorded changes", BLUE),
    ("Artifacts", len(data["artifacts"]),
     "Document inventory", BLUE)
]

elements = [
    text(24, 38, "Governance overview", 23, NAVY, 700)
]

for i, (label, value, detail, color) in enumerate(tiles):
    x = 24 + (i % 2) * 264
    y = 62 + (i // 2) * 126

    elements.extend([
        rect(x, y, 248, 110),
        text(x+16, y+27, label, 17, SLATE, 600),
        text(x+16, y+65, value, 30, color, 700),
        text(x+16, y+91, detail, 13, GREY)
    ])

save_svg(
    "governance-overview.svg", 560, 580,
    elements, "Governance register overview"
)

# 4. Risk distribution
elements = [
    text(24, 38, "Architecture risk profile", 23, NAVY, 700),
    text(24, 66, "Existing architecture ratings", 15, GREY)
]

ratings = [
    ("High", AMBER),
    ("Medium-High", AMBER),
    ("Medium", BLUE),
    ("TBD", GREY)
]

maximum = max([risk_counts[r] for r, _ in ratings] + [1])

for i, (rating, color) in enumerate(ratings):
    y = 105 + i * 65
    count = risk_counts[rating]
    width = 270 * count / maximum

    elements.extend([
        text(24, y+17, rating, 16, SLATE, 600),
        rect(180, y, 270, 24, "#E2E8F0",
             "#E2E8F0", 5),
        rect(180, y, width, 24, color, color, 5),
        text(485, y+18, count, 19, NAVY, 700, "middle")
    ])

elements.append(
    text(24, 390,
         f"Formal probability/impact assessment pending: {unrated}",
         14, GREY)
)

save_svg(
    "risk-profile.svg", 560, 420,
    elements, "Architecture risk profile"
)

# 5. G2 readiness
g2 = [
    r for r in data["stage-gates"]
    if r["gate"] == "G2"
    and r.get("record_type") == "Acceptance condition"
]

g2_authorization = next(
    r for r in data["stage-gates"]
    if r["gate"] == "G2"
    and r.get("record_type") == "Authorization"
)

authorization_status = g2_authorization["status"]

completed = sum(
    r["status"] in ("Complete", "Approved") for r in g2
)

elements = [
    text(24, 38, "G2 readiness", 23, NAVY, 700),
    text(24, 76,
         f"{completed} of {len(g2)} conditions complete",
         23, BLUE, 700)
]

for i, row in enumerate(g2):
    y = 104 + i * 44
    done = row["status"] in ("Complete", "Approved")

    elements.extend([
        f'<circle cx="36" cy="{y+12}" r="7" '
        f'fill="{GREEN if done else GREY}"/>',
        text(54, y+17, row["id"], 15, NAVY, 600),
        text(180, y+17, row["status"], 16,
             GREEN if done else GREY, 600)
    ])

authorization_y = 116 + 44 * len(g2)

elements.extend([
    rect(24, authorization_y, 512, 72),
    text(42, authorization_y + 25,
         "Formal G2 authorization", 15, SLATE),
    text(42, authorization_y + 52,
         authorization_status, 22,
         GREEN if authorization_status == "Approved"
         else AMBER, 700)
])

save_svg(
    "g2-readiness.svg", 560, authorization_y + 96,
    elements, "Planning gate readiness and authorization"
)

# 6. Effort-weighted workstream progress
wbs = data["wbs"]
parents = {r["parent_id"] for r in wbs if r["parent_id"]}
leaves = [r for r in wbs if r["id"] not in parents]

def number(row, field):
    return float(row.get(field) or 0)

def weighted_progress(rows):
    effort = sum(number(r, "baseline_hours") for r in rows)
    if not effort:
        return None
    return sum(
        number(r, "baseline_hours")
        * number(r, "completion_pct")
        for r in rows
    ) / effort

progress = None
workstreams = defaultdict(list)

if program["wbs_baselined"]:
    progress = weighted_progress(leaves)
    for row in leaves:
        workstreams[row["workstream"]].append(row)

elements = [
    text(24, 38, "Delivery progress", 23, NAVY, 700)
]

if progress is None:
    elements.extend([
        text(24, 86, "Baseline pending", 26, GREY, 700),
        text(24, 118, "Awaiting PLN-001 and detailed WBS",
             16, SLATE),
        text(24, 150, "No delivery percentage reported",
             15, GREY)
    ])
    height = 180
else:
    elements.append(
        text(24, 80, f"Overall: {progress:.0f}%",
             26, BLUE, 700)
    )

    for i, (name, rows) in enumerate(workstreams.items()):
        y = 110 + i * 82
        pct = weighted_progress(rows)

        elements.append(
            text(24, y+17, name, 16, NAVY, 600)
        )

        if pct is not None:
            elements.extend([
                rect(24, y+30, 430, 18,
                     "#E2E8F0", "#E2E8F0", 5),
                rect(24, y+30, 430*pct/100, 18,
                     BLUE, BLUE, 5),
                text(490, y+45, f"{pct:.0f}%",
                     17, NAVY, 700, "middle")
            ])
        else:
            elements.append(
                text(24, y+45, "Not estimated", 15, GREY)
            )

    height = 130 + 82*len(workstreams)

save_svg(
    "delivery-progress.svg", 560, height,
    elements, "Effort-weighted delivery progress"
)

# 7. Generate Markdown command centre
def cell(value):
    return str(value or "Pending").replace("|", "\\|").replace(
        "\n", " "
    )

def table(headers, rows):
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"]*len(headers)) + " |"
    ]
    for row in rows:
        lines.append(
            "| " + " | ".join(cell(v) for v in row) + " |"
        )
    return "\n".join(lines)

rating_order = {
    "Critical": 5, "High": 4, "Medium-High": 3,
    "Medium": 2, "Low": 1, "TBD": 0
}

def risk_priority(row):
    if row["residual_score"]:
        return int(row["residual_score"])
    if row["inherent_score"]:
        return int(row["inherent_score"])
    return {
        "Critical": 25, "High": 16,
        "Medium-High": 10, "Medium": 9,
        "Low": 4, "TBD": 0
    }.get(row["existing_rating"], 0)

top_risks = sorted(
    open_items("risks"),
    key=risk_priority, reverse=True
)[:3]

reporting_date = date.fromisoformat(
    program["reporting_date"]
)

overdue = []
upcoming = []

for name in names:
    for row in open_items(name):
        due = row.get("due_date")
        if due:
            days = (
                date.fromisoformat(due) - reporting_date
            ).days
            item = (
                row["id"],
                row.get("description")
                or row.get("criterion") or name,
                due, row.get("owner", "Pending")
            )
            if days < 0:
                overdue.append(item)
            elif days <= 7:
                upcoming.append(item)

md = [
    "# Enterprise Resilience Simulation Program",
    "## GOV-001 — Governance Command Centre",
    "",
    f'**Version:** {program["governance_version"]}',
    "",
    f'**Reporting date:** {program["reporting_date"]}',
    "",
    "**Status:** Governance foundation",
    "",
    "> Generated from authoritative governance registers. "
    "Do not edit this dashboard manually.",
    "",
    "## 1. Executive overview",
    "",
    "![Program health](assets/program-health.svg)",
    "",
    "![Program lifecycle](assets/lifecycle-roadmap.svg)",
    "",
    "## 2. Delivery health",
    "",
    "![Delivery progress](assets/delivery-progress.svg)",
    "",
    "[Detailed WBS](registers/wbs.csv) · "
    "[Dependencies](registers/dependencies.csv)",
    "",
    "## 3. Governance overview",
    "",
    "![Governance overview](assets/governance-overview.svg)",
    "",
    "![Risk profile](assets/risk-profile.svg)",
    "",
    "### Top three risks requiring attention",
    "",
    table(
        ["ID", "Risk", "Existing rating", "Mitigation"],
        [(r["id"], r["description"],
          r["existing_rating"], r["mitigation"])
         for r in top_risks]
    ),
    "",
    "Formal risk assessments remain subject to PLN-001."
    if unrated else "Formal risk assessments recorded.",
    "",
    "### Assumptions requiring validation",
    "",
    table(
        ["ID", "Assumption", "Validation"],
        [(r["id"], r["description"], r["validation_method"])
         for r in open_items("assumptions")[:3]]
    ),
    "",
    "### Decisions requiring attention",
    ""
]

pending_decisions = open_items("decisions")

md.append(
    table(
        ["ID", "Decision", "Status"],
        [(r["id"], r["description"], r["status"])
         for r in pending_decisions[:3]]
    ) if pending_decisions else
    "No outstanding decision requests recorded."
)

md.extend([
    "",
    "### Overdue items",
    "",
    table(["ID", "Item", "Due", "Owner"], overdue)
    if overdue else
    "No overdue items with assigned due dates.",
    "",
    "### Upcoming items — next seven days",
    "",
    table(["ID", "Item", "Due", "Owner"], upcoming)
    if upcoming else
    "No upcoming items with assigned due dates.",
    "",
    "## 4. Artifact approvals",
    "",
    table(
        ["Artifact", "Version", "Status"],
        [
            (
                f'[{r["id"]} — {r["title"]}](../../{r["path"]})'
                if r["path"] else
                f'{r["id"]} — {r["title"]}',
                r["version"], r["status"]
            )
            for r in data["artifacts"]
        ]
    ),
    "",
    "## 5. G2 readiness",
    "",
    "![G2 readiness](assets/g2-readiness.svg)",
    "",
    table(
        ["ID", "Criterion", "Status"],
        [(r["id"], r["criterion"], r["status"]) for r in g2]
    ),
    "",
    f"**Formal G2 authorization:** {authorization_status}",
    "",
    "Completion of acceptance conditions does not "
    "automatically authorize engineering execution.",
    "",
    "### Requirements traceability",
    "",
    "Baseline established; detailed coverage verification required."
    if program["traceability_baselined"] else
    "Baseline pending — individual mapping and test coverage "
    "will be completed before G2.",
    "",
    "### Governance exceptions",
    "",
    table(
        ["ID", "Exception", "Status"],
        [(r["id"], r["description"], r["status"])
         for r in data["exceptions"]]
    ),
    "",
    "## 6. Source registers",
    ""
])

for name in names:
    label = name.replace("-", " ").title()
    md.append(f"- [{label}](registers/{name}.csv)")

md.extend([
    "",
    "---",
    "All financial projections and business scenarios "
    "are hypothetical. Engineering execution remains "
    "subject to formal authorization.",
    ""
])

dashboard = GOV / "GOV-001-command-centre.md"
dashboard.write_text(
    "\n".join(line.rstrip() for line in md).rstrip() + "\n",
    encoding="utf-8"
)

print(f"GENERATED: {dashboard.name}")
print("\nPASS: Governance Command Centre generated")
print(f"SVG assets: {len(list(ASSETS.glob('*.svg')))}")
print(f"Source records: {sum(map(len, data.values()))}")
