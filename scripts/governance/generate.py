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

# GOV001 LIVE EXTENSION

extra = ["daily-tasks","daily-capacity","financial-baseline","cost-tracker","contingency","planned-checks","machine-workload"]
for n in extra: data[n]=load(n)
base_cost=sum(float(r["amount"]) for r in data["financial-baseline"] if r["id"] in ("FIN-1","FIN-2","FIN-3"))
reserve=46600
spent=sum(float(r["modeled_base_cost"]) for r in data["cost-tracker"])
drawn=sum(float(r["amount"]) for r in data["contingency"] if r["status"]=="Approved")
assert 0<=drawn<=reserve
hours=sum(float(r["baseline_hours"] or 0) for r in data["wbs"])
remaining=sum(float(r["remaining_hours"] or 0) for r in data["wbs"])
md2=["", "## 7. Live delivery and modeled cost", "", f"Planned effort: {hours:g}h; remaining: {remaining:g}h. No effort contingency. Dates provisional until G2.", "", f"Base budget: ${base_cost:,.0f}; modeled consumption: ${spent:,.0f}; remaining: ${base_cost-spent:,.0f}. Central reserve retained: ${reserve-drawn:,.0f}.", "", "![Modeled cost burndown](assets/cost-burndown.svg)", "", "### Daily tasks", "", table(["Date","Task","WBS","Status"],[(r["date"],r["task"],r["wbs_id"],r["status"]) for r in sorted(data["daily-tasks"],key=lambda r:r["date"],reverse=True)[:10]]) if data["daily-tasks"] else "No execution tasks recorded; G2 pending.", "", "### Additional registers", ""]
for n in extra: md2.append(f"- [{n}](registers/{n}.csv)")
md2 += ["", "Trace mappings are planned candidates, not validated evidence. Cost entries are hypothetical, not actual expenditure."]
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
 f.write('\n\nResource-constrained float is not established; technical-only float requires resequencing to use. Warranty includes a minimum 14 calendar days.\n\n')
 f.write(table(['Critical activity','Forecast finish','Technical float (h)'],[(r['activity'],r['forecast_end'],r['technical_float_hours']) for r in activities if r['critical_path']=='Yes' and r['status']!='Complete'][:12]))
 f.write('\n\n![Integrated schedule](assets/integrated-schedule.svg)\n')
import datetime as _dt
packages=[r for r in data['wbs'] if r.get('activity_type')=='Summary']
origin=min(_dt.date.fromisoformat(r['baseline_start']) for r in packages)
span=max(1,max((_dt.date.fromisoformat(r['baseline_end'])-origin).days+1 for r in packages))
el=[text(12,24,'Integrated schedule — candidate',16)]
for i,r in enumerate(packages):
 y=48+i*32; a=(_dt.date.fromisoformat(r['baseline_start'])-origin).days; b=(_dt.date.fromisoformat(r['baseline_end'])-origin).days+1
 el.append(text(12,y,r['id']+' '+r['activity'][:38],11));el.append(f'<rect x="{12+530*a/span:.2f}" y="{y+5}" width="{max(2,530*(b-a)/span):.2f}" height="8" fill="#315f9b"/>')
save_svg('integrated-schedule.svg',560,60+32*len(packages),el,'Integrated schedule')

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
 f.write('\n## Daily delivery — reporting date '+str(asof)+'\n\n')
 for label,items in [('Today', [r for r in active if r['forecast_start']<=str(asof)<=r['forecast_end']]),('Next five working days',[r for r in active if any(r['forecast_start']<=d<=r['forecast_end'] for d in nextdays)]),('Blocked or overdue',[r for r in active if r['status']=='Blocked' or r['forecast_end']<str(asof)]),('Completed this week',[r for r in data['wbs'] if r['actual_end'] and str(asof-timedelta(days=asof.weekday()))<=r['actual_end']<=str(asof)])]:
  f.write('\n### '+label+'\n\n'+(table(cols,rows(items)) if items else 'None recorded.')+'\n')
 f.write('\n### Workstream effort progress\n\n'+table(['Workstream','Planned h','Remaining h'],[(ws,sum(float(r['baseline_hours'] or 0) for r in data['wbs'] if r['workstream']==ws),sum(float(r['remaining_hours'] or 0) for r in data['wbs'] if r['workstream']==ws)) for ws in sorted({r['workstream'] for r in data['wbs'] if r['workstream']})])+'\n')
 f.write('\n### Technical sequencing sensitivity (not resource float)\n\n'+table(['ID','Activity','Technical float h'],[(r['id'],r['activity'],r['technical_float_hours']) for r in active if r['technical_float_hours'] and float(r['technical_float_hours'])<=8][:15])+'\n')
 f.write('\nWarranty: daily checks are planned in [daily capacity](registers/daily-capacity.csv). Forecast dates remain manually controlled; no automatic resource optimization is claimed.\n')
# Time-phase existing budget proportionally to planned human effort; not a new estimate.
alloc=defaultdict(float)
for r in data['daily-capacity']:
 if r['kind']=='Human':alloc[r['date']]+=float(r['hours'])
all_days=sorted(set(alloc)|{r['date'] for r in data['cost-tracker']}); total=sum(alloc.values()); origin=date.fromisoformat(all_days[0])-timedelta(days=1); span=max(1,(date.fromisoformat(all_days[-1])-origin).days)
planned=base_cost; actual=base_cost; pp=[(55,50)]; ap=[(55,50)]; low=min(0,base_cost-spent); scale=max(1,base_cost-low)
for d in all_days:
 planned-=base_cost*alloc[d]/total;actual-=sum(float(r['modeled_base_cost']) for r in data['cost-tracker'] if r['date']==d); x=55+480*(date.fromisoformat(d)-origin).days/span;pp.append((x,50+140*(base_cost-planned)/scale))
 if d<=str(asof):ap.append((x,50+140*(base_cost-actual)/scale))
el=[text(15,23,'Base budget remaining — CAD',16),text(55,43,f'${base_cost:,.0f}',12),text(55,210,str(origin),11),text(535,210,all_days[-1],11,anchor='end'),text(15,235,'Blue: planned allocation · Green: modeled consumption',12),text(15,255,f'Reserve retained: ${reserve-drawn:,.0f}',12)]
for pts,color in [(pp,'#315f9b'),(ap,'#15803d')]:
 el.append('<polyline points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)+'" fill="none" stroke="'+color+'" stroke-width="2"/>')
save_svg('cost-burndown.svg',560,270,el,'Planned versus modeled base budget remaining')
with dashboard.open('a',encoding='utf8') as f:f.write('\nCost curve uses proportional planned human effort allocation of the existing base budget; it is not a vendor payment forecast. No actual cost is inferred from effort.\n')
