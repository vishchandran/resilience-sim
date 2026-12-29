from pathlib import Path
from datetime import date
from html import escape
from collections import Counter, defaultdict
import csv
import json
import sys

from validate import validate

# Mandatory validation remains active under Python -O.
def _require_condition(condition, message=None):
    if not condition:
        if message is None:
            raise AssertionError()
        raise AssertionError(message())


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
    "exceptions", "daily-tasks"
]

data = {name: load(name) for name in names}

from engineering_issues import refresh
engineering_issues = refresh(GOV)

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
def risk_band(score):
    if not score: return 'Unassessed'
    n=int(score)
    return 'High' if n>=10 else 'Medium' if n>=5 else 'Low'
risk_counts=Counter(risk_band(r['residual_score']) for r in open_items('risks'))
unrated=risk_counts['Unassessed']

tiles = [
    ("Risks", len(open_items("risks")),
     f'{risk_counts["High"]} current High ratings', AMBER),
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
el=[text(24,38,'Program risk profile',23,NAVY,700),text(24,66,'Current / target (not demonstrated)',15,GREY)]
for j,(prefix,label) in enumerate([('AR-','Architecture'),('PR-','Program')]):
    rs=[r for r in open_items('risks') if r['id'].startswith(prefix)]
    el.append(text(24,100+j*170,label+' — '+str(len(rs)),17,NAVY,700))
    for i,(band,color) in enumerate([('High','#b45353'),('Medium',BLUE),('Low',GREEN)]):
        y=115+j*170+i*40
        c=sum(risk_band(r['residual_score'])==band for r in rs); q=sum(risk_band(r.get('target_score'))==band for r in rs)
        el.extend([text(24,y+15,band,14,SLATE),rect(150,y,250*c/max(1,len(rs)),10,color,color,2),rect(150,y+13,250*q/max(1,len(rs)),8,'#94a3b8','#94a3b8',2),text(430,y+15,f'{c} / {q}',15,NAVY)])
el.append(text(24,425,f'Unassessed current risks: {unrated}',14,GREY))
save_svg('risk-profile.svg',560,450,el,'Current and target risk profile')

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

delivery_rows = [
    r for r in leaves
    if number(r, "baseline_hours") > 0
]

delivery_activities = [
    r for r in delivery_rows
    if r.get("activity_type") == "Activity"
]

baseline_effort = sum(
    number(r, "baseline_hours") for r in delivery_rows
)

earned_effort = sum(
    number(r, "baseline_hours")
    * number(r, "completion_pct") / 100
    for r in delivery_rows
)

actual_effort = (
    sum(number(r, "actual_hours") for r in data["daily-tasks"])
    if program.get("baseline_version") == "V2" else
    sum(number(r, "actual_hours") for r in delivery_rows)
)

remaining_effort = sum(
    number(r, "remaining_hours") for r in delivery_rows
)

completed_count = sum(
    r["status"] == "Complete"
    for r in delivery_activities
)

if program["wbs_baselined"]:
    progress = weighted_progress(delivery_rows)
    for row in delivery_rows:
        name = row["workstream"].strip()
        if name:
            workstreams[name].append(row)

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
    elements.extend([
        text(24, 80, f"Overall: {progress:.2f}%",
             26, BLUE, 700),

        rect(24, 98, 512, 12,
             "#E2E8F0", "#E2E8F0", 5)
    ])

    if progress > 0:
        elements.append(
            rect(24, 98, 512*progress/100, 12,
                 BLUE, BLUE, 1)
        )

    elements.extend([
        text(24, 145, "Activities completed", 14, SLATE),
        text(24, 172,
             f"{completed_count} / {len(delivery_activities)}",
             22, NAVY, 700),

        text(290, 145, "Baseline effort earned", 14, SLATE),
        text(290, 172,
             f"{earned_effort:g} / {baseline_effort:g}h",
             22, NAVY, 700),

        text(24, 212, "Actual effort", 14, SLATE),
        text(24, 239, f"{actual_effort:g}h",
             22, NAVY, 700),

        text(290, 212, "Remaining estimated effort", 14, SLATE),
        text(290, 239, f"{remaining_effort:g}h",
             22, NAVY, 700),

        text(24, 285, "Workstream progress", 18, NAVY, 700)
    ])

    for i, (name, rows) in enumerate(sorted(workstreams.items())):
        y = 300 + i * 82
        pct = weighted_progress(rows)

        elements.extend([
            text(24, y+17, name, 16, NAVY, 600),
            rect(24, y+30, 430, 18,
                 "#E2E8F0", "#E2E8F0", 5),
            text(490, y+45, f"{pct:.0f}%",
                 17, NAVY, 700, "middle")
        ])

        if pct > 0:
            elements.append(
                rect(24, y+30, 430*pct/100, 18,
                     BLUE, BLUE, 5)
            )

    height = 320 + 82*len(workstreams)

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
    f'**Snapshot reporting date (not live):** {program["reporting_date"]}',
    "",
    "**Status:** Approved governance framework",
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
        ["ID", "Risk", "Current rating", "Mitigation"],
        [(r["id"], r["description"],
          risk_band(r["residual_score"]), r["mitigation"])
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

# GOV001 LIVE EXTENSION

extra = ["daily-tasks","daily-capacity","financial-baseline","financial-projection","baseline-v2-reconciliation","cost-tracker","contingency","planned-checks","machine-workload"]
for n in extra: data[n]=load(n)
base_cost=sum(float(r["amount"]) for r in data["financial-baseline"] if r["id"] in ("FIN-1","FIN-2","FIN-3"))
reserve=46600
baseline_effort = sum(
    float(r["baseline_hours"] or 0)
    for r in (delivery_rows if program.get("baseline_version") == "V2" else data["wbs"])
)
actual_effort = sum(
    float(r["actual_hours"] or 0) for r in data["daily-tasks"]
)
if program.get("baseline_version") == "V2":
    historical_basis = program["calculation_policy"]["historical_financial_basis"]
    historical_hours = float(historical_basis["baseline_effort_hours"])
    historical_budget = float(historical_basis["modeled_base_budget"])
    _require_condition(historical_hours > 0, None)
    _require_condition(abs(base_cost - historical_budget) < 0.005, None)
    modeled_rate = historical_budget / historical_hours
    approved_financial = program["approved_v2_financial_baseline"]
    base_cost = float(approved_financial["baseline_delivery_cost"])
    reserve = float(approved_financial["contingency_reserve"])
else:
    modeled_rate = base_cost / baseline_effort if baseline_effort else 0

# Derived cost entries: daily actual effort is the source.
data["cost-tracker"] = [
    {
        "id": "COST-" + r["id"],
        "date": r["date"],
        "wbs_id": r["wbs_id"],
        "modeled_base_cost": str(
            float(r["actual_hours"] or 0) * modeled_rate
        ),
        "description": "Hypothetical effort-based budget allocation",
        "evidence_ref": r["evidence_ref"],
    }
    for r in data["daily-tasks"]
    if float(r["actual_hours"] or 0) > 0
]

with (GOV / "registers/cost-tracker.csv").open(
    "w", newline="", encoding="utf8"
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "id", "date", "wbs_id", "modeled_base_cost",
            "description", "evidence_ref"
        ],
        lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(data["cost-tracker"])

spent = sum(
    float(r["modeled_base_cost"]) for r in data["cost-tracker"]
)
drawn=sum(float(r["amount"]) for r in data["contingency"] if r["status"]=="Approved")
_require_condition((0 <= drawn <= reserve), None)
hours=sum(float(r["baseline_hours"] or 0) for r in (delivery_rows if program.get("baseline_version") == "V2" else data["wbs"]))
remaining=sum(float(r["remaining_hours"] or 0) for r in (delivery_rows if program.get("baseline_version") == "V2" else data["wbs"]))
non_wbs_remaining = sum(
    float(r["remaining_hours"] or 0)
    for r in data["daily-tasks"]
    if not r["wbs_id"].strip()
    and r["status"] != "Complete"
)
md2=["", "## 7. Live delivery and modeled cost", "", f"Baseline effort: {hours:g}h; actual: {actual_effort:g}h; remaining WBS: {remaining:g}h; remaining non-WBS: {non_wbs_remaining:g}h; forecast: {actual_effort+remaining+non_wbs_remaining:g}h.", "", f"Base budget: ${base_cost:,.0f}; modeled consumption: ${spent:,.0f}; remaining: ${base_cost-spent:,.0f}. Central reserve retained: ${reserve-drawn:,.0f}.", "", f"Modeled blended rate: ${modeled_rate:,.2f}/h; forecast base cost: ${(actual_effort+remaining+non_wbs_remaining)*modeled_rate:,.0f}; forecast saving: ${base_cost-(actual_effort+remaining+non_wbs_remaining)*modeled_rate:,.0f}.", "", "![Program financial performance](assets/cost-burndown.svg)", "", "### Daily tasks", "", table(["Date","Task","WBS","Status"],[(r["date"],r["task"],r["wbs_id"],r["status"]) for r in sorted(data["daily-tasks"],key=lambda r:r["date"],reverse=True)[:10]]) if data["daily-tasks"] else "No execution tasks recorded; G2 pending.", "", "### Additional registers", ""]
for n in extra: md2.append(f"- [{n}](registers/{n}.csv)")
md2 += ["", "Trace mappings are planned candidates, not validated evidence. Cost entries are hypothetical, not actual expenditure."]
if program.get("baseline_version") == "V2":
    md2 += ["", "### Baseline V2 reconciliation", "", "Calculations use detailed WBS activities only; roll-up rows are retained but excluded from totals to prevent double-counting. Formal requirement acceptance remains pending release-gate evidence. See [V2 financial projection](registers/financial-projection.csv) for the approved funding baseline and capacity exposure."]
with dashboard.open("a",encoding="utf8") as f:f.write("\n".join(md2)+"\n")
points=[(0,base_cost)]; running=base_cost
for d in sorted({r["date"] for r in data["cost-tracker"]}):
 running-=sum(float(r["modeled_base_cost"]) for r in data["cost-tracker"] if r["date"]==d);points.append((len(points),running))
scale=max(base_cost,1);lo=min(0,running);span=scale-lo
xy=[(65+460*i/max(1,len(points)-1),55+120*(scale-v)/span) for i,v in points]
el=[text(20,25,"Modeled base budget remaining (CAD)",16),text(65,45,f"${base_cost:,.0f}",13),text(65,205,"Baseline",12),text(525,205,"Latest",12,anchor="end"),text(20,235,f"Reserve retained: ${reserve-drawn:,.0f}",14)]
el.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in xy)+'" fill="none" stroke="#4278AD" stroke-width="3"/>')
for x,y in xy:el.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#4278AD"/>')
el.append(text(525,185,f"Remaining ${running:,.0f}",13,anchor="end"))
save_svg("cost-burndown.svg",560,255,el,"Modeled cost burndown")

# DETAILED SCHEDULE VIEW
activities=[r for r in data['wbs'] if r.get('activity_type')!='Summary']
with dashboard.open('a',encoding='utf8') as f:
 f.write('\n## Integrated lifecycle schedule\n\n[Detailed WBS with predecessors, successors and float](registers/wbs.csv). Dependencies CSV is a derived validator input, not a separately maintained plan.\n\n')
 f.write(table(['Milestone / gate','Baseline','Forecast','Status'],[(r['activity'],r['baseline_end'],r['forecast_end'],r['status']) for r in activities if r.get('activity_type') in ('Gate','Milestone')]))
 f.write('\n\nResource-constrained float is not established; technical-only float requires resequencing to use. ' + ('Each release requires at least 14 calendar days of operational transition before G3 authorization.' if program.get('baseline_version') == 'V2' else 'Warranty includes a minimum 14 calendar days.') + '\n\n')
 f.write(table(['Critical activity','Forecast finish','Technical float (h)'],[(r['activity'],r['forecast_end'],r['technical_float_hours']) for r in activities if r['critical_path']=='Yes' and r['status']!='Complete'][:12]))
 f.write('\n\n![Integrated schedule](assets/integrated-schedule.svg)\n')


# FOCUSED DELIVERY V1
from datetime import timedelta
asof=date.fromisoformat(program['reporting_date'])
byid={r['id']:r for r in data['wbs']}
active=[r for r in data['wbs'] if r.get('activity_type')=='Activity' and r['status']!='Complete']
cols=['ID','Activity','Forecast finish','Remaining h','Status']
def rows(items):return [(r['id'],r['activity'],r['forecast_end'],r['remaining_hours'],r['status']) for r in items]
nextdays=[];d=asof
while len(nextdays)<5:
 d+=timedelta(days=1)
 if d.weekday()<5:nextdays.append(str(d))
with dashboard.open('a',encoding='utf8') as f:
 f.write('\n## Delivery outlook — as of '+str(asof)+'\n\n')
 for label,items in [('Scheduled for '+str(asof), [r for r in active if r['forecast_start']<=str(asof)<=r['forecast_end']]),('Upcoming activities — '+nextdays[0]+' to '+nextdays[-1],[r for r in active if any(r['forecast_start']<=d<=r['forecast_end'] for d in nextdays)]),('Blocked or overdue as of '+str(asof),[r for r in active if r['status']=='Blocked' or r['forecast_end']<str(asof)]),('Completed — '+str(asof-timedelta(days=asof.weekday()))+' to '+str(asof),[r for r in data['wbs'] if r['actual_end'] and str(asof-timedelta(days=asof.weekday()))<=r['actual_end']<=str(asof)])]:
  f.write('\n### '+label+'\n\n'+(table(cols,rows(items)) if items else 'No activities recorded for this reporting period.')+'\n')
 f.write('\n### Workstream effort progress\n\n'+table(['Workstream','Planned h','Remaining h'],[(ws,sum(float(r['baseline_hours'] or 0) for r in data['wbs'] if r['workstream']==ws),sum(float(r['remaining_hours'] or 0) for r in data['wbs'] if r['workstream']==ws)) for ws in sorted({r['workstream'] for r in data['wbs'] if r['workstream']})])+'\n')
 f.write('\n### Technical sequencing sensitivity (not resource float)\n\n'+table(['ID','Activity','Technical float h'],[(r['id'],r['activity'],r['technical_float_hours']) for r in active if r['technical_float_hours'] and float(r['technical_float_hours'])<=8][:15])+'\n')
 f.write('\n' + ('Baseline human allocations are recorded in [daily capacity](registers/daily-capacity.csv); they are not a resource-feasible schedule.' if program.get('baseline_version') == 'V2' else 'Warranty: daily checks are planned in [daily capacity](registers/daily-capacity.csv).') + ' Forecast dates remain manually controlled; no automatic resource optimization is claimed.\n')
# Cumulative modeled cost performance.
from math import ceil

alloc = defaultdict(float)
for r in data['daily-capacity']:
    if r['kind'] == 'Human':
        alloc[date.fromisoformat(r['date'])] += float(r['hours'])

consumption = defaultdict(float)
for r in data['cost-tracker']:
    consumption[date.fromisoformat(r['date'])] += float(
        r['modeled_base_cost']
    )

total = sum(alloc.values())

if total <= 0 or hours <= 0 or base_cost <= 0:
    raise ValueError("Invalid financial performance baseline")

planned_today = base_cost * sum(
    h for d, h in alloc.items() if d <= asof
) / total

earned_value = earned_effort * modeled_rate
program_remaining_wbs_effort = remaining
program_remaining_non_wbs_effort = sum(
    float(r["remaining_hours"] or 0)
    for r in data["daily-tasks"]
    if not r["wbs_id"].strip()
    and r["status"] != "Complete"
)
program_remaining_effort = (
    program_remaining_wbs_effort
    + program_remaining_non_wbs_effort
)
program_forecast_effort = actual_effort + program_remaining_effort
program_earned_variance = earned_effort - actual_effort
forecast = program_forecast_effort * modeled_rate
saving = base_cost - forecast
cost_variance = earned_value - spent
schedule_variance = earned_value - planned_today

cpi = earned_value / spent if spent > 0 else None
spi = earned_value / planned_today if planned_today > 0 else None

approved_budget = base_cost + reserve
reserve_available = reserve - drawn
budget_remaining = base_cost - spent

BLUE = '#315f9b'
GREEN = '#15803d'
SLATE = '#64748b'
RED = '#b91c1c'
GRID = '#cbd5e1'
LIGHT = '#e2e8f0'

def money(value):
    return f'${value:,.0f}'

def signed_money(value):
    return ('+' if value >= 0 else '-') + money(abs(value))

def line(x1, y1, x2, y2, color, width=1, dash=''):
    return (
        f'<line x1="{x1}" y1="{y1}" '
        f'x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="{width}" '
        f'stroke-dasharray="{dash}"/>'
    )

def cost_rect(x, y, width, height, color, radius=3):
    return (
        f'<rect x="{x}" y="{y}" width="{max(0,width):.2f}" '
        f'height="{height}" rx="{radius}" fill="{color}"/>'
    )

def polyline(points, color, dash=''):
    coords = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
    return (
        f'<polyline points="{coords}" fill="none" '
        f'stroke="{color}" stroke-width="2.5" '
        f'stroke-linejoin="round" '
        f'stroke-dasharray="{dash}"/>'
    )

def dot(x, y, color):
    return (
        f'<circle cx="{x}" cy="{y}" r="4" '
        f'fill="{color}" stroke="white" stroke-width="1"/>'
    )

el = [
    text(20, 30, 'Program financial performance', 20),
    text(20, 52, f'Reporting date: {asof} | CAD', 12, SLATE),

    text(20, 83, 'Total approved budget', 13),
    text(20, 115, money(approved_budget), 29),
]

base_width = 660 * base_cost / approved_budget

el.extend([
    cost_rect(20, 132, base_width-2, 14, BLUE),
    cost_rect(20+base_width, 132, 660-base_width, 14, SLATE),

    text(20, 169, 'Base budget', 12),
    text(20, 194, money(base_cost), 22, BLUE),

    text(370, 169, 'Contingency', 12),
    text(370, 194, money(reserve), 22),
    text(370, 211, f'{reserve/base_cost:.0%} of base budget', 11),

    line(20, 229, 680, 229, GRID),

    text(20, 254, 'Actual cost to date', 13),
    text(20, 281, money(spent), 24),

    text(370, 254, 'Remaining base budget', 13),
    text(370, 281, money(budget_remaining), 24),

    text(20, 311, 'Delivery completion', 13),
    text(20, 337, f'{earned_effort/hours:.2%}', 22),

    text(370, 311, 'Base budget consumed', 13),
    text(370, 337, f'{spent/base_cost:.2%}', 22),

    line(20, 355, 680, 355, GRID),
    text(20, 382, 'Cost and delivery performance', 17),
])

comparison_max = max(
    planned_today, spent, earned_value, 1
)

for label, value, yy, color in [
    ('Planned cost to date', planned_today, 411, SLATE),
    ('Actual cost to date', spent, 456, BLUE),
    ('Budgeted value of completed work', earned_value, 501, GREEN),
]:
    el.append(text(20, yy, label, 13))
    el.append(text(
        680, yy, money(value), 14, anchor='end'
    ))
    el.append(cost_rect(20, yy+8, 660, 15, LIGHT))
    el.append(cost_rect(
        20, yy+8, 660*value/comparison_max, 15, color
    ))

cpi_label = f'{cpi:.2f}' if cpi is not None else 'N/A'
spi_label = f'{spi:.2f}' if spi is not None else 'N/A'

el.extend([
    text(20, 556, 'Cost efficiency (CPI)', 13),
    text(
        20, 584, cpi_label, 24,
        GREEN if cpi is not None and cpi >= 1 else SLATE
    ),

    text(370, 556, 'Schedule performance (SPI)', 13),
    text(
        370, 584, spi_label, 24,
        GREEN if spi is not None and spi >= 1 else SLATE
    ),

    text(
        20, 608,
        'Cost variance: ' + signed_money(cost_variance),
        12, GREEN if cost_variance >= 0 else RED
    ),

    text(
        370, 608,
        'Schedule variance: ' + signed_money(schedule_variance),
        12, GREEN if schedule_variance >= 0 else RED
    ),
])

if cpi is not None:
    el.append(text(
        20, 633,
        f'${cpi:.2f} of budgeted work delivered per $1 consumed.',
        12
    ))

el.append(text(
    20, 653,
    'Actual cost above plan alone does not indicate overspending.',
    11, SLATE
))

el.extend([
    line(20, 671, 680, 671, GRID),
    text(20, 698, 'Forecast and contingency', 17),

    text(20, 726, 'Forecast base cost', 13),
    text(20, 753, money(forecast), 23),

    text(
        370, 726,
        'Forecast saving' if saving >= 0 else 'Forecast overrun',
        13
    ),
    text(
        370, 753, money(abs(saving)), 23,
        GREEN if saving >= 0 else RED
    ),

    text(20, 783, 'Contingency utilized', 13),
    text(20, 809, money(drawn), 21),

    text(370, 783, 'Contingency available', 13),
    text(370, 809, money(reserve_available), 21),
])

if forecast > approved_budget:
    health = 'RED - forecast exceeds approved funding'
    health_color = RED
elif forecast > base_cost or cost_variance < 0:
    health = 'AMBER - cost pressure requires review'
    health_color = SLATE
else:
    health = 'GREEN - within base budget'
    health_color = GREEN

el.extend([
    text(20, 844, 'Financial health', 13),
    text(20, 868, health, 16, health_color),

    line(20, 887, 680, 887, GRID),
    text(20, 915, 'Cumulative cost trend', 17),
])

origin = min(set(alloc) | set(consumption) | {asof})
origin -= timedelta(days=1)
finish = max(set(alloc) | set(consumption) | {asof})
span = max(1, (finish-origin).days)

left, right = 80, 670
top, bottom = 950, 1155

upper = max(base_cost, forecast, spent, 1)
tick = max(1, ceil(upper/5/10000)*10000)
ceiling = tick*5

def xpos(d):
    return left + (right-left)*(d-origin).days/span

def ypos(value):
    return bottom - (bottom-top)*value/ceiling

for i in range(6):
    value = i*tick
    yy = ypos(value)
    el.append(line(left, yy, right, yy, GRID))
    label = '$0' if value == 0 else f'${value/1000:g}k'
    el.append(text(
        left-10, yy+4, label, 11, anchor='end'
    ))

planned_points = [(xpos(origin), ypos(0))]
actual_points = [(xpos(origin), ypos(0))]
forecast_points = [(xpos(asof), ypos(spent))]

planned_cumulative = 0
actual_cumulative = 0
future_cumulative = 0

future_hours = sum(
    h for d, h in alloc.items() if d > asof
)

for i in range(1, span+1):
    day = origin + timedelta(days=i)

    planned_cumulative += base_cost*alloc[day]/total
    planned_points.append((
        xpos(day), ypos(planned_cumulative)
    ))

    if day <= asof:
        actual_cumulative += consumption[day]
        actual_points.append((
            xpos(day), ypos(actual_cumulative)
        ))
    elif future_hours > 0:
        future_cumulative += alloc[day]
        projected = spent + (
            forecast-spent
        )*future_cumulative/future_hours
        forecast_points.append((
            xpos(day), ypos(projected)
        ))

el.append(line(
    left, ypos(base_cost), right, ypos(base_cost),
    SLATE, 1, '3 4'
))

el.append(polyline(planned_points, SLATE))
el.append(polyline(actual_points, BLUE))

if len(forecast_points) > 1:
    el.append(polyline(forecast_points, GREEN, '7 4'))

today_x = xpos(asof)

el.append(line(
    today_x, top, today_x, bottom, SLATE, 1, '3 3'
))

el.append(dot(today_x, ypos(planned_today), SLATE))
el.append(dot(today_x, ypos(spent), BLUE))

el.append(text(
    max(left+50, min(right-50, today_x)),
    939, 'Reporting date', 11, SLATE, anchor='middle'
))

el.extend([
    text(left, 1177, str(origin), 11),
    text(right, 1177, str(finish), 11, anchor='end'),

    line(20, 1202, 48, 1202, SLATE, 3),
    text(56, 1206, 'Planned', 12),

    line(220, 1202, 248, 1202, BLUE, 3),
    text(256, 1206, 'Actual', 12),

    line(420, 1202, 448, 1202, GREEN, 3, '7 4'),
    text(456, 1206, 'Forecast', 12),

    text(20, 1235, 'All financial figures are hypothetical.', 12),
    text(
        20, 1255,
        'Actual cost is modeled from recorded effort.',
        11, SLATE
    ),
    text(
        20, 1273,
        'Contingency is excluded from CPI and SPI calculations.',
        11, SLATE
    ),
])

save_svg(
    'cost-burndown.svg', 700, 1290, el,
    'Program financial performance'
)
with dashboard.open('a',encoding='utf8') as f:f.write('\nCost curve uses proportional planned human effort allocation of the existing base budget; it is not a vendor payment forecast. Modeled consumption is derived automatically from recorded actual hours using the blended base-budget allocation rate. It does not represent actual expenditure.\n')


# RESPONSIVE SCHEDULE VIEWS
from datetime import date as _date, timedelta as _delta
from html import escape as _esc
import textwrap as _tw
_w=data['wbs']
def _day(r,k): return _date.fromisoformat(r[k])
_start=min(_day(r,'baseline_start') for r in _w if r.get('baseline_start'))
_end=max(_day(r,k) for r in _w for k in ('baseline_end','forecast_end') if r.get(k))
_span=(_end-_start).days+1
_phases=['Initiation','Planning','Execution','Pre-Production','Production','Program Closure' if program.get('baseline_version') == 'V2' else 'Warranty']
def _chart(name,title,rows):
    W=1200; L=650; R=1175; top=100
    def x(d): return L+8+(d-_start).days/_span*(R-L-16)
    def txt(a,b,s,size=14,weight='normal'):
        return f'<text x="{a}" y="{b}" font-size="{size}" font-weight="{weight}" fill="#18354c">{_esc(str(s))}</text>'
    wrapped=[_tw.wrap((r['id']+'  '+r['activity']).strip(),43,break_long_words=True) for r in rows]
    heights=[max(38,18*len(lines)+14) for lines in wrapped]; H=top+sum(heights)+20
    e=[txt(18,30,title,23,'bold'),txt(18,53,'Slate: baseline | Blue: forecast | Diamond: milestone or gate | Green: complete',14)]
    for a,s in [(18,'Activity'),(405,'Start'),(525,'Finish')]: e.append(txt(a,82,s,14,'bold'))
    y=top
    for i,(r,lines,rh) in enumerate(zip(rows,wrapped,heights)):
        e.append(f'<rect x="12" y="{y}" width="1176" height="{rh}" fill="{"#edf2f7" if i%2==0 else "#ffffff"}"/>')
        y+=rh
    m=_start.replace(day=1)
    while m<=_end:
        a=x(max(m,_start)); e.append(f'<line x1="{a}" y1="90" x2="{a}" y2="{H-20}" stroke="#cbd5e1"/>'); e.append(txt(a+2,82,m.strftime('%b %y'),12)); m=(m.replace(day=28)+_delta(days=4)).replace(day=1)
    for a in (395,515,640): e.append(f'<line x1="{a}" y1="65" x2="{a}" y2="{H-20}" stroke="#cbd5e1"/>')
    y=top
    for r,lines,rh in zip(rows,wrapped,heights):
        event=r.get('activity_type') in ('Gate','Milestone'); yy=y+rh/2
        for j,line in enumerate(lines): e.append(txt(18,y+19+j*18,line,14,'bold' if event else 'normal'))
        a=_day(r,'forecast_start'); b=_day(r,'forecast_end'); ba=_day(r,'baseline_start'); bb=_day(r,'baseline_end')
        e.append(txt(405,yy+5,'—' if event else a.strftime('%d %b %y'),13)); e.append(txt(525,yy+5,b.strftime('%d %b %y'),13))
        c='#15803d' if r['status']=='Complete' else '#315f9b'
        if event:
            xx=x(b); e.append(f'<path d="M{xx} {yy-6} l6 6 -6 6 -6 -6 Z" fill="{c}"/>'); e.append(f'<circle cx="{x(bb)}" cy="{yy+10}" r="2" fill="#64748b"/>')
        else:
            e.append(f'<line x1="{x(ba)}" y1="{yy+9}" x2="{x(bb+_delta(days=1))}" y2="{yy+9}" stroke="#64748b" stroke-width="3"/>')
            e.append(f'<rect x="{x(a)}" y="{yy-7}" width="{max(2,x(b+_delta(days=1))-x(a))}" height="12" rx="2" fill="{c}"/>')
        y+=rh
    save_svg(name,W,H,e,title)

_exec=[]
for ph in _phases:
    rr=[r for r in _w if r['phase']==ph and r.get('forecast_start')]
    if not rr: continue
    _exec.append(dict(id='',activity=ph,activity_type='Summary',status='Planned',**{k:(min if k.endswith('start') else max)(r[k] for r in rr if r.get(k)) for k in ('baseline_start','baseline_end','forecast_start','forecast_end')}))
    if ph=='Planning':
        g1=next((r for r in _w if r['id']=='LIFE-G1'),None)
        if g1:
            for k in ('baseline_start','forecast_start'): _exec[-1][k]=g1[k.replace('start','end')]
    _exec.extend(r for r in rr if r.get('activity_type') in ('Gate','Milestone'))
_chart('integrated-schedule.svg','Lifecycle schedule — candidate',_exec)
_chart('work-package-schedule.svg','Work package schedule — candidate',[r for r in _w if r.get('activity_type')=='Summary'])
with dashboard.open('a',encoding='utf8') as f:
    f.write('\n[Work package Gantt chart](assets/work-package-schedule.svg) · [Detailed activity schedule](registers/wbs.csv)\n\nCriticality and usable resource float remain pending validation; no inferred critical path is shown.\n')

# Suppress empty critical activity table in generated dashboard.
import re as _schedule_re
_text=dashboard.read_text(encoding='utf8')
_text=_schedule_re.sub(r'(?m)^\|\s*Critical activity\s*\|[^\n]*\n\|[ :|\-]+\|\s*\n(?=\s*(?:\n|!|#|$))','Critical path and resource-constrained float: pending validation.\n',_text)
dashboard.write_text(_text,encoding='utf8')

# SIMPLIFIED WBS VIEW V1
# Rolling effort buffer projection.
# Original baseline effort and schedule remain unchanged.
fields = [
    'id', 'workstream', 'status', 'activity', 'baseline_start', 'baseline_end',
    'actual_start', 'actual_end', 'baseline_hours',
    'actual_hours', 'buffer_hours', 'predecessors'
]

parents = {
    r['parent_id'] for r in data['wbs']
    if r.get('parent_id')
}

activities = sorted(
    [
        r for r in data['wbs']
        if r['id'] not in parents
        and float(r.get('baseline_hours') or 0) > 0
        and str(r.get('start_work_hour') or '').strip() != ''
    ],
    key=lambda r: (
        float(r['start_work_hour']),
        r['id']
    )
)

balance = 0.0
projected_overrun = 0.0
buffers = {}

for r in activities:
    buffers[r['id']] = f"{max(0, balance):g}"

    if r['status'] == 'Complete':
        planned = float(r.get('baseline_hours') or 0)
        actual = float(r.get('actual_hours') or 0)
        balance += planned - actual
    else:
        # Future savings cannot be recognized in advance.
        # Account for forecast overrun without recognizing future savings.
        planned = float(r.get('baseline_hours') or 0)
        actual = float(r.get('actual_hours') or 0)
        activity_remaining = float(r.get('remaining_hours') or 0)
        projected_overrun = max(
            0, actual + activity_remaining - planned
        )
        break

# Preserve approved V2 release attribution in the execution view.
is_v2_wbs = program.get("baseline_version") == "V2"
release_attribution = {}

if is_v2_wbs:
    source_path = (
        GOV / "baselines/v2/Baseline-V2-WBS-monthly-releases.csv"
    )
    with source_path.open(encoding="utf-8-sig", newline="") as source_file:
        for source_row in csv.DictReader(source_file):
            source_id = source_row["WBS ID"]
            if source_id in release_attribution:
                raise ValueError("Duplicate approved WBS ID: " + source_id)
            release_attribution[source_id] = source_row["WS/Rlse"]

    if set(release_attribution) != {r["id"] for r in data["wbs"]}:
        raise ValueError("Approved V2 WBS attribution coverage mismatch")

# V2 presentation hierarchy and release coverage.
presentation_rows = data["wbs"]
if is_v2_wbs:
    import re
    from decimal import Decimal, ROUND_HALF_UP

    hierarchy = defaultdict(list)
    roots = []
    for item in data["wbs"]:
        if item.get("parent_id"):
            hierarchy[item["parent_id"]].append(item)
        else:
            roots.append(item)

    def ordered_subtree(item):
        yield item
        for child in hierarchy.get(item["id"], []):
            yield from ordered_subtree(child)

    presentation_rows = [
        item for root in roots
        for item in ordered_subtree(root)
    ]

    if (
        len(presentation_rows) != len(data["wbs"])
        or len({r["id"] for r in presentation_rows})
        != len(data["wbs"])
    ):
        raise ValueError("Invalid WBS presentation hierarchy")

    for item in presentation_rows:
        identifier = item["id"]
        label = release_attribution[identifier]

        if identifier in hierarchy:
            releases = sorted({
                release
                for descendant in ordered_subtree(item)
                for release in re.findall(
                    r"R[123]",
                    release_attribution[descendant["id"]]
                )
            })
            if releases and item["workstream"].startswith("WS"):
                release_attribution[identifier] = (
                    item["workstream"] + "/" + "+".join(releases)
                )

        if identifier == "LIFE-G4" and not label:
            release_attribution[identifier] = "Program-wide"

    if not all(release_attribution.values()):
        raise ValueError("Missing WBS release attribution")

with (GOV/'wbs-execution.csv').open(
    'w', newline='', encoding='utf8'
) as f:
    writer = csv.writer(f, lineterminator='\n')
    writer.writerow([
        'WBS ID', 'WS/Rlse' if is_v2_wbs else 'WS', 'Status', 'Activity', 'Plan Start', 'Plan End',
        'Act Start', 'Act End', 'Plan (h)',
        'Actual (h)', 'Buffer (h)',
        'Depends On'
    ])

    children = defaultdict(list)
    for item in data['wbs']:
        if item.get('parent_id'):
            children[item['parent_id']].append(item)

    def descendant_leaves(item):
        descendants = children.get(item['id'], [])
        if not descendants:
            return [item]
        return [
            leaf
            for child in descendants
            for leaf in descendant_leaves(child)
        ]

    for r in presentation_rows:
        row = dict(r)
        row['buffer_hours'] = buffers.get(r['id'], '')

        if r['id'] in children:
            leaves = descendant_leaves(r)
            statuses = [item['status'] for item in leaves]

            starts = [
                item['actual_start'] for item in leaves
                if item.get('actual_start')
            ]
            ends = [
                item['actual_end'] for item in leaves
                if item.get('actual_end')
            ]

            complete = all(s == 'Complete' for s in statuses)

            if complete:
                row['status'] = 'Complete'
            elif 'Blocked' in statuses:
                row['status'] = 'Blocked'
            elif starts or any(
                s in ('Complete', 'In Progress')
                for s in statuses
            ):
                row['status'] = 'In Progress'
            else:
                row['status'] = 'Planned'

            row['actual_start'] = min(starts) if starts else ''
            row['actual_end'] = max(ends) if complete and ends else ''

            planned = sum(
                float(item.get('baseline_hours') or 0)
                for item in leaves
            )

            actual = sum(
                float(item.get('actual_hours') or 0)
                for item in leaves
            )

            row['baseline_hours'] = f"{planned:g}"
            row['actual_hours'] = f"{actual:g}" if starts else ''

        if is_v2_wbs:
            row['workstream'] = release_attribution[row['id']]

        if is_v2_wbs:
            for key in (
                "baseline_hours", "actual_hours", "buffer_hours"
            ):
                if str(row.get(key, "")).strip():
                    row[key] = str(
                        Decimal(str(row[key])).quantize(
                            Decimal("0.1"),
                            rounding=ROUND_HALF_UP
                        )
                    )

        writer.writerow([row.get(k, '') for k in fields])

with dashboard.open('a', encoding='utf8') as f:
    f.write(
        '\n## Simplified WBS\n\n'
        '[WBS — Delivery and Execution Tracker](wbs-execution.csv) · '
        '[Technical scheduling register](registers/wbs.csv). '
        'Generated view: do not edit. '
        'Unused effort buffer carries forward to the next activity. '
        'Original baseline effort and dates remain unchanged.\n\n'
        f'**Completed WBS activity savings (WBS-only):** {max(0, balance):g} hours.\n\n'
        f'**Projected open activity overrun:** {projected_overrun:g} hours.\n\n'
        f'**Projected WBS-only available buffer:** {max(0, balance - projected_overrun):g} hours.\n\n'
        f'**Projected unabsorbed overrun:** {max(0, projected_overrun - balance):g} hours.\n\n'
        f'**Unabsorbed WBS-only effort overrun:** {max(0, -balance):g} hours.\n'
    )



# Comprehensive human-readable WBS tracker.
if is_v2_wbs:
    from datetime import date

    def md_cell(value):
        return (
            escape(str(value))
            .replace("|", "&#124;")
            .replace("\n", " ")
        )

    def fixed_cell(value):
        return (
            md_cell(value)
            .replace("-", "\u2011")
            .replace(" ", "\u00a0")
            .replace("/", "/\u2060")
            .replace("+", "\u2060+\u2060")
        )

    def compact_date(value):
        return (
            fixed_cell(
                date.fromisoformat(value).strftime("%d-%b-%y")
            )
            if value else "—"
        )

    with (GOV / "wbs-execution.csv").open(
        encoding="utf-8", newline=""
    ) as f:
        published_rows = list(csv.DictReader(f))

    lines = [
        "# WBS — Delivery and Execution Tracker",
        "",
        "[Command Centre](GOV-001-command-centre.md) · "
        "[CSV export](wbs-execution.csv)",
        "",
        "Generated from the authoritative WBS register. "
        "Dates: DD-MMM-YY. Effort: hours. "
        "Parent activities are bold.",
        "",
        "| WBS ID | WS/Rlse | Status | Activity | Plan Start | Plan End | Act Start | Act End | Plan (h) | Actual (h) | Buffer (h) | Depends On |",
        "|---|---|---|---|---|---|---|---|---:|---:|---:|---|",
    ]

    for item in published_rows:
        cells = [
            fixed_cell(item["WBS ID"]),
            fixed_cell(item["WS/Rlse"]),
            fixed_cell(item["Status"]),
            md_cell(item["Activity"]),
            compact_date(item["Plan Start"]),
            compact_date(item["Plan End"]),
            compact_date(item["Act Start"]),
            compact_date(item["Act End"]),
            fixed_cell(item["Plan (h)"] or "—"),
            fixed_cell(item["Actual (h)"] or "—"),
            fixed_cell(item["Buffer (h)"] or "—"),
            "; ".join(
                fixed_cell(dep.strip())
                for dep in item["Depends On"].split(";")
            ) if item["Depends On"] else "—",
        ]

        if item["WBS ID"] in hierarchy:
            cells = ["**" + cell + "**" for cell in cells]

        lines.append("| " + " | ".join(cells) + " |")

    (GOV / "wbs-execution.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


# GOV001 V2 EXECUTIVE PRESENTATION
from executive_dashboard import render
render(globals())

from engineering_issues import CLOSED
open_engineering = [r for r in engineering_issues if r['Status'].strip().lower() not in CLOSED]
critical_high = sum(r['Priority'] in ('Critical', 'High') for r in open_engineering)
issue_summary = (f'**Engineering issues:** {len(open_engineering)} open; {critical_high} Critical/High. '
                 '[Engineering issues register](engineering-issues-register.md).\n\n')
report = dashboard.read_text(encoding='utf-8')
marker = '### Priority issues\n'
if report.count(marker) != 1:
    raise ValueError('Missing or duplicate priority issues section')
dashboard.write_text(report.replace(marker, marker + issue_summary), encoding='utf-8')
