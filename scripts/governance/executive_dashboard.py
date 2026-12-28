"""GOV-001 V2: executive presentation over validated governance data."""

from report_details import build_details
from management_attention import render_attention
from datetime import date, timedelta
from pathlib import Path
from html import escape
from collections import defaultdict
import textwrap

NAVY = "#18344E"
BLUE = "#315F9B"
GREEN = "#15803D"
SLATE = "#64748B"
RED = "#B91C1C"
AMBER = "#B45309"
LIGHT = "#E2E8F0"
WHITE = "#FFFFFF"

def render(ctx):
    gov = ctx["GOV"]
    data = ctx["data"]
    program = ctx["program"]
    asof = ctx["asof"]
    dashboard = ctx["dashboard"]
    save = ctx["save_svg"]
    txt = ctx["text"]
    rect = ctx["rect"]
    table = ctx["table"]

    hours = ctx["hours"]
    actual = ctx["actual_effort"]
    remaining = ctx["program_remaining_effort"]
    forecast_effort = ctx["program_forecast_effort"]
    remaining_wbs = ctx["program_remaining_wbs_effort"]
    remaining_non_wbs = ctx["program_remaining_non_wbs_effort"]
    earned = ctx["earned_effort"]
    base = ctx["base_cost"]
    spent = ctx["spent"]
    reserve = ctx["reserve"]
    drawn = ctx["drawn"]
    forecast = ctx["forecast"]
    saving = ctx["saving"]
    pv = ctx["planned_today"]
    ev = ctx["earned_value"]
    cpi = ctx["cpi"]
    spi = ctx["spi"]
    balance = ctx["program_earned_variance"]
    overrun = ctx["projected_overrun"]

    wbs = data["wbs"]
    parents = {r["parent_id"] for r in wbs if r["parent_id"]}
    leaves = [r for r in wbs if r["id"] not in parents]
    activities = [
        r for r in leaves if r["activity_type"] == "Activity"
    ]
    events = [
        r for r in leaves
        if r["activity_type"] in ("Gate", "Milestone")
    ]

    def num(r, key):
        return float(r.get(key) or 0)

    def money(v):
        return ("-" if v < 0 else "") + f"${abs(v):,.0f}"

    def signed(v, suffix="h"):
        return f"{v:+,.2f}".rstrip("0").rstrip(".") + suffix

    def ratio(v):
        return f"{v:.2f}" if v is not None else "N/A"

    def image(name, title):
        return f"![{title}](assets/{name}.svg)"

    def terminal(r):
        return r.get("status", "").lower() in {
            "closed", "resolved", "complete", "completed",
            "approved", "implemented", "validated", "cancelled"
        }

    def display_status(r):
        note = r.get("schedule_note", "")
        if not terminal(r) and "HOLD:" in note:
            return "HOLD"
        return r["status"]

    held_events = [
        r for r in events if display_status(r) == "HOLD"
    ]

    pending_effort = [
        r for r in activities
        if r["status"] == "In Progress"
        and r.get("actual_start")
        and not r.get("actual_hours", "").strip()
    ]

    reporting_notes = []

    if program.get("baseline_version") == "V2":
        reporting_notes.append(
            "**Baseline V2 reconciliation:** 278 WBS records and 1,119 traceability records are active. "
            "Calculations use detailed activities only (685.5h); 34 roll-up rows are retained but excluded "
            "from totals. Formal requirement acceptance remains pending release-gate evidence. "
            "Capacity/funding exposure is unapproved and escalated in `registers/financial-projection.csv`."
        )
        reporting_notes.append(
            "**December 27 historical controls:** 56.0667h WBS actual + 25.5h non-WBS actual = "
            "81.5667h total. The V2 source detailed actual fields total 56.5h (+0.4333h disclosed "
            "reconciliation delta); approved V2 candidate remaining effort is 595h, while the "
            "mechanical source-row derivation is 596.5h (+1.5h disclosed delta)."
        )

    for r in held_events:
        hold_note = r["schedule_note"].split("HOLD:", 1)[1].strip()
        reporting_notes.append(
            f"**{r['id']} — {r['activity']}: HOLD.** "
            + hold_note
        )

    if pending_effort:
        refs = ", ".join(r["id"] for r in pending_effort)
        reporting_notes.append(
            "**Forecast qualification:** Actual effort remains "
            f"unconfirmed for {refs}. Current effort and modeled "
            "financial forecasts use recorded actuals and retained "
            "remaining estimates; they are provisional pending "
            "reconciliation."
        )

    def cards(name, title, items, footer=""):
        e = [txt(20, 32, title, 22, NAVY, 700)]
        for i, (label, value, color) in enumerate(items):
            x = 20 + (i % 2) * 320
            y = 52 + (i // 2) * 88
            e.extend([
                rect(x, y, 304, 76, WHITE, LIGHT, 8),
                txt(x+14, y+24, label, 14, SLATE),
                txt(x+14, y+55, value, 24, color, 700)
            ])
        h = 60 + ((len(items)+1)//2)*88
        if footer:
            for i, s in enumerate(textwrap.wrap(footer, 82)):
                e.append(txt(20, h+14+i*17, s, 12, SLATE))
            h += 20 + 17*len(textwrap.wrap(footer, 82))
        save(name+".svg", 660, h, e, title)

    def bars(name, title, items, maximum, footer=""):
        maximum = max(maximum, 1)
        e = [txt(20, 32, title, 22, NAVY, 700)]
        for i, (label, value, display, color) in enumerate(items):
            y = 65 + i*53
            e.extend([
                txt(20, y, label, 14, NAVY),
                txt(640, y, display, 15, NAVY, 700, "end"),
                rect(20, y+9, 620, 15, LIGHT, LIGHT, 3),
                rect(20, y+9,
                     round(620*min(1,max(0,value/maximum)), 2),
                     15, color, color, 3)
            ])
        h = 65 + len(items)*53
        if footer:
            lines = textwrap.wrap(footer, 85)
            for i, s in enumerate(lines):
                e.append(txt(20, h+i*17, s, 12, SLATE))
            h += 17*len(lines)+8
        save(name+".svg", 660, h, e, title)

    # Preserve the full generated legacy report as supporting detail.
    legacy_report = dashboard.read_text(encoding="utf-8")

    # 01 — Executive summary.
    rag = program["overall_rag"]
    rag_color = {
        "GREEN": GREEN, "AMBER": AMBER, "RED": RED
    }.get(rag, SLATE)

    closure = next(
        (r for r in events if r["id"] == "LIFE-G6"), None
    )
    baseline_end = (
        closure["baseline_end"] if closure else
        max(r["baseline_end"] for r in leaves)
    )
    forecast_end = (
        closure["forecast_end"] if closure else
        max(r["forecast_end"] for r in leaves)
    )
    variance = (
        date.fromisoformat(forecast_end) -
        date.fromisoformat(baseline_end)
    ).days

    cards("exec-summary", "Executive program health", [
        ("Overall health", rag, rag_color),
        ("Earned completion", f"{earned/hours:.2%}", NAVY),
        ("Baseline closure", baseline_end, NAVY),
        ("Forecast closure", forecast_end, NAVY),
        ("Net earned effort variance", signed(balance),
         GREEN if balance >= 0 else RED),
        ("Forecast base saving", money(saving),
         GREEN if saving >= 0 else RED),
    ], f"Reporting date: {asof} | "
       f"Closure variance: {variance:+d} calendar days")

    # Calendar-proportional lifecycle timeline.
    phase_rows = []
    for phase in program["lifecycle"]:
        rows = [
            r for r in leaves
            if r["phase"] == phase["name"]
            and r["baseline_start"] and r["forecast_start"]
        ]
        if rows:
            phase_rows.append((phase, rows))

    all_dates = [
        date.fromisoformat(r[k])
        for r in leaves
        for k in ("baseline_start", "baseline_end",
                  "forecast_start", "forecast_end",
                  "actual_start", "actual_end")
        if r.get(k)
    ]

    start = min(all_dates + [asof])
    end = max(all_dates + [asof]) + timedelta(days=1)
    span = max(1, (end-start).days)

    left, right = 205, 675
    top = 110
    row_height = 104
    bottom = top + len(phase_rows)*row_height

    def x(d):
        if isinstance(d, str):
            d = date.fromisoformat(d)
        return left + (right-left)*(d-start).days/span

    e = [
        txt(20, 32, "Overall program timeline", 22, NAVY, 700),
        txt(20, 55,
            f"{start:%d %b %Y} to "
            f"{end-timedelta(days=1):%d %b %Y}",
            13, SLATE)
    ]

    # Alternating phase backgrounds.
    for i in range(len(phase_rows)):
        y = top+i*row_height
        e.append(rect(
            12, y-8, 676, row_height,
            WHITE if i%2==0 else "#F1F5F9",
            "none", 0
        ))

    # Include the first partial month.
    month = start.replace(day=1)
    while month < end:
        xx = x(max(month,start))
        e.extend([
            f'<line x1="{xx}" y1="95" x2="{xx}" '
            f'y2="{bottom-8}" stroke="{LIGHT}"/>',
            txt(xx, 86, month.strftime("%b"), 12, SLATE)
        ])
        month = (
            month.replace(day=28)+timedelta(days=4)
        ).replace(day=1)

    # Draw reporting marker behind the bars.
    xx = x(asof)
    e.append(
        f'<line x1="{xx}" y1="95" x2="{xx}" '
        f'y2="{bottom}" stroke="{BLUE}" '
        'stroke-width="1.5" stroke-dasharray="4 4"/>'
    )

    for i, (phase, rows) in enumerate(phase_rows):
        y = top+i*row_height

        bs = min(r["baseline_start"] for r in rows)
        be = max(r["baseline_end"] for r in rows)
        fs = min(r["forecast_start"] for r in rows)
        fe = max(r["forecast_end"] for r in rows)

        starts = [
            r["actual_start"] for r in rows
            if r["actual_start"]
        ]
        ends = [
            r["actual_end"] for r in rows
            if r["actual_end"]
        ]

        if phase["name"] == "Planning":
            g1 = next(
                (r for r in events if r["id"]=="LIFE-G1"),
                None
            )
            if g1:
                bs = g1["baseline_end"]
                fs = g1["forecast_end"]

        color = {
            "Closed": GREEN,
            "Active": BLUE
        }.get(phase["status"], SLATE)

        # All dates stay outside the chart area.
        e.extend([
            txt(20,y+12,phase["name"],15,NAVY,700),
            txt(20,y+30,phase["status"],12,color),
            txt(20,y+48,
                date.fromisoformat(fs).strftime("%d %b %Y"),
                11,SLATE),
            txt(20,y+63,
                "to "+date.fromisoformat(fe).strftime("%d %b %Y"),
                11,SLATE)
        ])

        def lane(a,b,yy,h,c):
            finish = date.fromisoformat(b)+timedelta(days=1)
            e.append(rect(
                x(a), yy, max(2,x(finish)-x(a)),
                h,c,"none",2
            ))

        # Dedicated lanes with vertical separation.
        lane(bs,be,y+4,7,SLATE)
        lane(fs,fe,y+23,12,color)

        if starts:
            actual_end = (
                max(ends) if ends else str(asof)
            )
            lane(min(starts),actual_end,y+46,7,GREEN)

        # Dedicated gate lane below all schedule bars.
        for r in rows:
            if r["activity_type"] == "Gate":
                gx = x(r["forecast_end"])
                gy = y+76
                gate = r["id"].replace("LIFE-","")
                e.append(
                    f'<path d="M{gx} {gy-5} '
                    'l5 5 -5 5 -5 -5 Z" '
                    f'fill="{NAVY}"/>'
                )
                anchor = "end" if gx>630 else "start"
                offset = -10 if gx>630 else 10
                e.append(txt(
                    gx+offset,gy+4,gate,
                    11,NAVY,700,anchor
                ))

    e.extend([
        txt(max(120,min(580,xx)),bottom+23,
            f"We are here: {asof:%d %b %Y}",
            13,BLUE,700,"middle")
    ])

    # Explicit legend with separate visual samples.
    legend_y = bottom+48
    for i,(label,c) in enumerate([
        ("Baseline",SLATE),
        ("Forecast",BLUE),
        ("Actual",GREEN)
    ]):
        lx = 20+i*170
        e.extend([
            rect(lx,legend_y,25,8,c,"none",2),
            txt(lx+33,legend_y+9,label,12,SLATE)
        ])

    e.append(txt(
        20,bottom+85,
        "Diamonds: stage gates | Dates shown: forecast",
        12,SLATE
    ))

    save("exec-timeline.svg",700,bottom+105,e,
         "Integrated program timeline")

    # 02 — Delivery and schedule.
    cards("exec-effort", "Integrated effort performance", [
        ("Approved baseline", f"{hours:g}h", NAVY),
        ("Forecast total", f"{forecast_effort:g}h", BLUE),
        ("Actual effort", f"{actual:g}h", NAVY),
        ("Remaining effort", f"{remaining:g}h", NAVY),
        ("Remaining WBS effort", f"{remaining_wbs:g}h", NAVY),
        ("Remaining non-WBS effort", f"{remaining_non_wbs:g}h", NAVY),
        ("Net earned variance", signed(balance),
         GREEN if balance >= 0 else RED),
        ("Forecast effort variance", signed(forecast_effort-hours),
         RED if forecast_effort > hours else GREEN),
    ])

    bars("exec-delivery", "Delivery performance", [
        ("Planned completion", pv/base, f"{pv/base:.2%}", SLATE),
        ("Effort consumed", actual/hours, f"{actual/hours:.2%}", BLUE),
        ("Earned completion", earned/hours, f"{earned/hours:.2%}", GREEN)
    ], max(pv/base, actual/hours, earned/hours, .05),
       "Bars use a common comparison scale; percentages refer to the full baseline.")

    workstreams = []
    for ws in sorted({r["workstream"] for r in leaves if r["workstream"]}):
        rr = [r for r in leaves if r["workstream"] == ws]
        planned = sum(num(r,"baseline_hours") for r in rr)
        if planned <= 0:
            continue
        done = sum(
            num(r,"baseline_hours") *
            num(r,"completion_pct")/100 for r in rr
        )
        workstreams.append(
            (ws, done/planned, f"{done/planned:.1%}", BLUE)
        )
    bars("exec-workstreams", "Workstream completion",
         workstreams, 1, "Weighted by baseline effort.")

    # 03 — Financial performance.
    cards("exec-budget", "Budget and forecast (CAD)", [
        ("Approved funding", money(base+reserve), NAVY),
        ("Base budget", money(base), NAVY),
        ("Modeled consumption", money(spent), BLUE),
        ("Remaining base", money(base-spent), NAVY),
        ("Forecast base cost", money(forecast), BLUE),
        ("Forecast saving", money(saving),
         GREEN if saving >= 0 else RED),
        ("Reserve utilized", money(drawn), NAVY),
        ("Reserve available", money(reserve-drawn), GREEN)
    ], "Hypothetical effort-based financial model; not actual expenditure.")

    bars("exec-earned-value", "Earned value comparison", [
        ("Planned value (PV)", pv, money(pv), SLATE),
        ("Modeled actual cost (AC)", spent, money(spent), BLUE),
        ("Earned value (EV)", ev, money(ev), GREEN)
    ], max(pv,spent,ev,1))

    cards("exec-financial-index", "Financial performance", [
        ("Cost performance index", ratio(cpi),
         GREEN if cpi is not None and cpi>=1 else SLATE),
        ("Schedule performance index", ratio(spi),
         GREEN if spi is not None and spi>=1 else SLATE),
        ("Cost variance", money(ev-spent),
         GREEN if ev>=spent else RED),
        ("Schedule variance", money(ev-pv),
         GREEN if ev>=pv else RED)
    ], "Contingency excluded from CPI and SPI.")

    # Reuse the existing validated cumulative financial curve.
    alloc = ctx["alloc"]
    consumption = ctx["consumption"]
    total = ctx["total"]
    origin = min(set(alloc)|set(consumption)|{asof})-timedelta(days=1)
    finish = max(set(alloc)|set(consumption)|{asof})
    days = max(1,(finish-origin).days)
    upper = max(base+reserve, forecast, spent, 1)
    l,r,t,b = 85,630,65,260

    def cx(d):
        return l+(r-l)*(d-origin).days/days

    def cy(v):
        return b-(b-t)*v/upper

    e = [txt(20,32,"Cumulative modeled cost",22,NAVY,700)]
    for i in range(5):
        v=upper*i/4
        yy=cy(v)
        e.extend([
            f'<line x1="{l}" y1="{yy}" x2="{r}" y2="{yy}" stroke="{LIGHT}"/>',
            txt(l-8,yy+4,money(v),11,SLATE,400,"end")
        ])
    planned = [(cx(origin),cy(0))]
    observed = [(cx(origin),cy(0))]
    projected = [(cx(asof),cy(spent))]
    p=a=f=0
    future=sum(h for d,h in alloc.items() if d>asof)
    for i in range(1,days+1):
        d=origin+timedelta(days=i)
        p+=base*alloc.get(d,0)/total
        planned.append((cx(d),cy(p)))
        if d<=asof:
            a+=consumption.get(d,0)
            observed.append((cx(d),cy(a)))
        elif future>0:
            f+=alloc.get(d,0)
            projected.append((cx(d),cy(spent+(forecast-spent)*f/future)))
    for pts,color,dash in [
        (planned,SLATE,""),(observed,BLUE,""),(projected,GREEN,"6 4")
    ]:
        coords=" ".join(f"{a:.2f},{b:.2f}" for a,b in pts)
        e.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.5" stroke-dasharray="{dash}"/>')
    e.extend([
        f'<line x1="{cx(asof)}" y1="{t}" x2="{cx(asof)}" y2="{b}" stroke="{BLUE}" stroke-dasharray="3 4"/>',
        txt(l,282,str(origin),12,SLATE),
        txt(r,282,str(finish),12,SLATE,400,"end"),
        txt(20,309,"Planned",13,SLATE,700),
        txt(230,309,"Actual",13,BLUE,700),
        txt(440,309,"Forecast",13,GREEN,700),
        txt(20,335,"Forecast distributed over remaining planned human capacity.",12,SLATE)
    ])
    save("exec-cost-trend.svg",660,352,e,"Cumulative cost trend")

    # 04 — Management attention.
    risks = sorted(
        [r for r in data["risks"] if not terminal(r)],
        key=lambda r: (-num(r,"residual_score"),r["id"])
    )[:3]

    severity = {"Critical":0,"High":1,"Medium":2,"Low":3}
    issues = sorted(
        [r for r in data["issues"] if not terminal(r)],
        key=lambda r: (
            severity.get(r["severity"],4),
            r["due_date"] or "9999-12-31",r["id"]
        )
    )[:3]

    decisions = sorted(
        [r for r in data["decisions"] if not terminal(r)],
        key=lambda r: (r["due_date"] or "9999-12-31",r["id"])
    )[:3]

    # 05 — Rolling seven-calendar-day outlook.
    window_end = asof+timedelta(days=7)
    upcoming = [
        r for r in activities
        if r["status"]!="Complete"
        and r["forecast_start"]<=str(window_end)
        and r["forecast_end"]>str(asof)
    ]
    upcoming.sort(key=lambda r:(r["forecast_end"],r["id"]))

    blocked = [
        r for r in activities
        if r["status"]!="Complete" and (
            r["status"]=="Blocked" or r["forecast_end"]<=str(asof)
        )
    ]
    blocked.extend(held_events)
    blocked.sort(key=lambda r: (r["forecast_end"], r["id"]))

    capacity = sum(
        num(r,"hours") for r in data["daily-capacity"]
        if r["kind"]=="Human"
        and str(asof)<r["date"]<=str(window_end)
    )

    cards("exec-outlook", "Next seven days", [
        ("Scheduled activities", str(len(upcoming)), NAVY),
        ("Baseline human allocation", f"{capacity:g}h", BLUE),
        ("Blocked or overdue", str(len(blocked)),
         RED if blocked else GREEN),
        ("Window ends", str(window_end), NAVY)
    ], "Human allocation is the baseline plan, not confirmed free capacity.")

    # 06 — Governance assurance.
    approved = sum(r["status"]=="Approved" for r in data["artifacts"])
    gates = sorted(
        [r for r in events if r["activity_type"]=="Gate"],
        key=lambda r:r["baseline_end"]
    )
    cards("exec-assurance", "Governance assurance", [
        ("Approved artifacts", f"{approved}/{len(data['artifacts'])}", GREEN),
        ("Completed gates",
         f"{sum(r['status']=='Complete' for r in gates)}/{len(gates)}",
         BLUE),
        ("Traceability baseline",
         "Established" if program["traceability_baselined"] else "Pending",
         NAVY),
        ("Execution authorization",
         "Authorized" if program["execution_authorized"] else "Pending",
         NAVY)
    ], "Traceability baseline does not establish verified test coverage.")

    def value(v):
        return v or "Not assigned"

    def section_table(headers, rows, empty):
        return table(headers,rows) if rows else empty

    md = [
        "# Enterprise Resilience Simulation Program",
        "## GOV-001 — Executive Command Centre V2",
        f"**Reporting snapshot:** {asof}  ",
        "**Generated view — do not edit manually.**",
        "",
        "## 01 — Executive Summary",
        image("exec-summary","Executive summary"),
        image("exec-timeline","Overall program timeline"),
        f"**Current phase:** {program['current_phase']}  ",
        f"**Next gate:** {program['next_gate']}",
        "",
        *reporting_notes,
        "",
        "## 02 — Delivery & Schedule Performance",
        image("exec-effort","Integrated effort"),
        image("exec-delivery","Delivery performance"),
        image("exec-workstreams","Workstream completion"),
        "",
        "### Key milestones",
        table(["Milestone / gate","Baseline","Forecast","Actual","Status"],[
            (r["activity"],r["baseline_end"],r["forecast_end"],
             r["actual_end"] or "—",display_status(r))
            for r in sorted(events,key=lambda r:r["baseline_end"])
        ]),
        "",
        "[Detailed Gantt](assets/work-package-schedule.svg) · "
        "[WBS tracker](wbs-execution.csv)",
        "",
        "## 03 — Financial Performance",
        image("exec-budget","Budget and forecast"),
        image("exec-earned-value","Earned value"),
        image("exec-financial-index","Financial indices"),
        image("exec-cost-trend","Cumulative cost trend"),
        f"**Financial health:** {ctx['health']}",
        "",
        "## 04 — Management Attention",
        *render_attention(data, ctx["engineering_issues"], asof, table),
        "### Priority risks",
        section_table(["ID","Risk","Owner","Mitigation","Due"],[
            (r["id"],r["description"],value(r["owner"]),
             r["mitigation"],value(r["due_date"])) for r in risks
        ],"No open risks recorded."),
        "",
        "### Priority issues",
        section_table(["ID","Issue","Owner","Resolution / action","Due"],[
            (r["id"],r["description"],value(r["owner"]),
             r["resolution"],value(r["due_date"])) for r in issues
        ],"No open issues recorded."),
        "",
        "### Pending decisions",
        section_table(["ID","Decision","Authority","Due"],[
            (r["id"],r["description"],value(r["authority"]),
             value(r["due_date"])) for r in decisions
        ],"No pending decisions recorded."),
        "",
        "[Exceptions](registers/exceptions.csv) · "
        "[All governance registers](registers/)",
        "",
        "## 05 — Upcoming Delivery Commitments",
        image("exec-outlook","Seven-day outlook"),
        section_table(["ID","Activity","Forecast finish","Remaining h"],[
            (r["id"],r["activity"],r["forecast_end"],r["remaining_hours"])
            for r in upcoming
        ],"No upcoming activities recorded."),
        "",
        "### Blocked or overdue",
        section_table(["ID","Activity","Forecast finish","Status"],[
            (r["id"],r["activity"],r["forecast_end"],display_status(r))
            for r in blocked
        ],"No blocked or overdue activities recorded."),
        "",
        "## 06 — Lifecycle & Governance Assurance",
        image("exec-assurance","Governance assurance"),
        table(["Gate","Target","Actual","Status"],[
            (r["activity"],r["forecast_end"],r["actual_end"] or "—",
             display_status(r)) for r in gates
        ]),
        f"**Formal G2 authorization:** {ctx['authorization_status']}",
        "",
        "[Artifact register](registers/artifacts.csv) · "
        "[Traceability register](registers/traceability.csv)",
        "",
        "[CI/CD evidence](https://github.com/vishchandran/resilience-sim/actions)",
        "",
        "---",
        "All financial figures are hypothetical. Reporting is based on the "
        "approved snapshot date, not real-time monitoring.",
        ""
    ]
    md.extend(build_details(legacy_report))
    dashboard.write_text("\n".join(line.rstrip() for line in md),encoding="utf-8")
    print("GENERATED: GOV-001 V2 executive dashboard")
