from pathlib import Path
from decimal import Decimal as D
from collections import Counter
from html import escape
import defusedxml.ElementTree as ET

# Mandatory validation remains active under Python -O.
def _require_condition(condition, message=None):
    if not condition:
        if message is None:
            raise AssertionError()
        raise AssertionError(message())


root=Path.cwd()
base=root/'docs/02-planning'
_require_condition(((base / 'PLN-002-requirements-specification.md').is_file()), lambda: ('Run from repository root'))
assets=base/'assets/program-plan'
assets.mkdir(parents=True,exist_ok=True)
inc=[12,55,35,45,45,28]
_require_condition((sum(inc) == 220), None)
ar=[20,20,16,16,9,15,15,12,15,16,12,15,12,20]
arr=[10,5,8,8,3,10,5,4,5,8,8,5,8,15]
pr=[20,16,16,12,16,12,12,9,12,12]
prr=[15,8,8,4,8,8,8,3,4,8]
def rating(n): return 'Critical' if n>=17 else 'High' if n>=10 else 'Medium' if n>=5 else 'Low'
a,b=[Counter(map(rating,x)) for x in (ar+pr,arr+prr)]
_require_condition((sum(a.values()) == sum(b.values()) == 24), None)
investment=D('240024.60'); annual=D(48750); gross=D(133500); net=gross-annual; ret=5*net-investment; roi=100*ret/investment
_require_condition((ret == D('183725.40')), None)
BLUE='#355C80'; SLATE='#64748B'; GREEN='#40846D'; INK='#172B42'
def svg(name,title,rows,footer='',maximum=None):
    # Each row has its own label and value line; bars never obscure text.
    h=65+len(rows)*62+(30 if footer else 0)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 {h}" role="img" aria-label="{escape(title,quote=True)}">',f'<rect width="560" height="{h}" rx="12" fill="#F5F8FC"/>',f'<text x="20" y="30" font-size="19" font-weight="bold" fill="{INK}">{escape(title)}</text>']
    for i,(label,value,display,color) in enumerate(rows):
        y=57+i*62
        parts.append(f'<text x="20" y="{y}" font-size="15" fill="{INK}">{escape(label)}</text>')
        parts.append(f'<text x="540" y="{y}" text-anchor="end" font-size="15" font-weight="bold" fill="{INK}">{escape(display)}</text>')
        if maximum:
            parts.append(f'<rect x="20" y="{y+10}" width="520" height="16" rx="4" fill="#DCE5EF"/>')
            parts.append(f'<rect x="20" y="{y+10}" width="{520*value/maximum:.2f}" height="16" rx="4" fill="{color}"/>')
    if footer: parts.append(f'<text x="20" y="{h-15}" font-size="12" fill="{INK}">{escape(footer)}</text>')
    parts.append('</svg>'); data='\n'.join(parts); ET.fromstring(data); (assets/name).write_text(data+'\n',encoding='utf-8')
svg('roadmap.svg','Delivery increments — base effort',[(f'I{i+1}* {n}',v,f'{v}h',BLUE if i<5 else GREEN) for i,(n,v) in enumerate(zip(['Engineering foundation','Banking and payments','Observability and visibility','Resilience and recovery','Simulation and testing','Production lifecycle and Warranty'],inc))],'* I1–I6: Delivery increments.',55)
svg('capacity.svg','Pre-Warranty capacity',[('Baseline capacity',240,'240h',SLATE),('Base effort',211,'211h',BLUE),('Effort with contingency',253.2,'253.2h',GREEN),('Potential capacity deficit',13.2,'13.2h',SLATE)],maximum=264)
svg('investment.svg','Hypothetical project investment',[('L0* estimate',410000,'$410,000',SLATE),('L2* estimate',float(investment),'$240,025',BLUE)],'* L0: Preliminary estimate; L2: Detailed planning estimate.',410000)
svg('risk-profile.svg','Risk exposure — inherent / target residual',[(k,a[k],f'{a[k]} / {b[k]}',BLUE) for k in ['Critical','High','Medium','Low']],'Bars show inherent counts; labels show both counts.',24)
svg('benefits.svg','Annual financial model',[('Gross benefit',133500,'$133,500',BLUE),('Recurring cost',48750,'$48,750',SLATE),('Net operating benefit',84750,'$84,750',GREEN)],maximum=133500)
# Signed cumulative cash flow with a common zero axis.
vals=[float(i*net-investment) for i in range(6)]
parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 310" role="img" aria-label="Five-year cumulative net financial benefit">','<rect width="560" height="310" rx="12" fill="#F5F8FC"/>','<text x="20" y="30" font-size="19" font-weight="bold" fill="#172B42">Cumulative net financial benefit</text>','<line x1="280" y1="48" x2="280" y2="270" stroke="#64748B"/>']
for i,v in enumerate(vals):
    y=55+i*36; w=abs(v)/250000*145
    parts += [f'<text x="20" y="{y+14}" font-size="14" fill="{INK}">Year {i}</text>',f'<rect x="{280-w if v<0 else 280:.2f}" y="{y}" width="{w:.2f}" height="18" rx="3" fill="{SLATE if v<0 else GREEN}"/>',f'<text x="540" y="{y+14}" text-anchor="end" font-size="14" fill="{INK}">{"−" if v<0 else "+"}${abs(v):,.0f}</text>']
parts += [f'<text x="20" y="295" font-size="14" fill="{INK}">Payback: {investment/net:.2f} years after Warranty</text>','</svg>']
(assets/'cumulative-benefit.svg').write_text('\n'.join(parts)+'\n',encoding='utf-8')
md=f'''# Enterprise Resilience Simulation Program
## PLN-001 — Integrated Program Plan

**Version:** 0.1 · **Date:** 2026-12-13 · **Status:** Planning definition approved; baseline pending

### 1. Executive program overview

Demonstrate proactive detection, safe recovery and measurable business continuity for simulated banking payments. Financial integrity and business recovery are assessed independently of technical recovery. The local simulation uses synthetic transactions and controlled failures; all enterprise financial figures are hypothetical.

| Delivery scope | Planning target |
|---|---:|
| Workstreams / increments / deliverables | 11 / 6 / 109 |
| Delivery lifecycle after G2* | 8 weeks |
| Mandatory Warranty | 14 calendar days |
| Base effort / contingency | 220h / 44h |

* G2 — Planning Baseline Review.

Scope includes customer banking, GMT* and Wire payments, observability, recovery orchestration, independent recovery assurance, Command Centre and eight resilience scenarios. Simulation execution capabilities are removed before Warranty. Physical disaster recovery and real payment network integration are outside scope.

* GMT — Global Money Transfer.

[Requirements](PLN-002-requirements-specification.md) · [Architecture](PLN-003-architecture-and-design.md)

**Program success scorecard — targets, not achieved results**

| Outcome | Acceptance target |
|---|---|
| Payment continuity | 99.95% availability for GMT and Wire |
| Proactive detection | Critical detectable failures visible within 6 seconds |
| Financial integrity | Zero lost acknowledged financial records, duplicate postings or unexplained discrepancies |
| Recovery assurance | All 8 scenarios meet applicable recovery and integrity criteria |
| Delivery assurance | 100% mandatory requirements traced to tests and evidence |
| Annual gross financial benefit | $133,500 hypothetical |

### 2. Delivery organization and accountability

| Workstream | Accountable engineering function |
|---|---|
| Infrastructure & environments | Infrastructure Engineering |
| Delivery pipeline & configuration | DevOps Engineering |
| Banking applications & payments | Application Engineering |
| Database & data platform | Database Platform Engineering |
| Security & identity | Information Security & Identity Engineering |
| Observability & alerting | Observability Engineering |
| Resilience & recovery | Resilience Engineering |
| Enterprise Resilience Command Centre | Command Centre Engineering |
| Simulation & workload | Simulation Engineering |
| Integrated testing & quality | Quality Engineering |
| Production & operational readiness | Site Reliability Engineering & Production Support |

Solution Architecture governs design and integration; Business Analysis validates business outcomes; Technical Program Management integrates delivery, dependencies, finances and governance. The Program Owner authorizes gates and material baseline changes. Teams are modeled enterprise functions sharing one actual human delivery resource supported by artificial intelligence.

### 3. Integrated delivery roadmap

![Delivery roadmap](assets/program-plan/roadmap.svg)

Milestones M1–M6* correspond to increment acceptance. Independent activities may overlap; mandatory handoffs and milestone acceptance remain ordered. G1* is closed; G2 authorizes Execution; G3 authorizes Pre-Production; G4 authorizes Production; G5 authorizes Warranty; G6 closes the program after operational handover.

* M1–M6 — Delivery milestones; G1–G6 — Lifecycle stage gates.

| Milestone | Exit condition |
|---|---|
| M1 | Reproducible foundation, security, telemetry and capacity benchmark |
| M2 | Integrated banking journeys, durable payment processing and reconciliation |
| M3 | Correlated telemetry, alerting and independent business visibility |
| M4 | Safe recovery, failover and independent recovery assurance |
| M5 | Eight scenarios validated; integrated quality, security and operational acceptance |
| M6 | Production validation, simulation removal, 14-day Warranty and accepted handover |

Contract-first design, reviewed interfaces and schemas, incremental integration and independent testing protect downstream delivery. Detailed activity dependencies and acceptance conditions reside in the governance registers.

### 4. Schedule and resource plan

Baseline calendar: 40h/week, Monday–Friday, eight hours/day. Weekend recovery capacity may increase this to 56h/week; it is not baseline capacity. Total modeled effort is 264h including 20% contingency against 320h gross eight-week capacity.

![Capacity constraint](assets/program-plan/capacity.svg)

The potential 13.2h pre-Warranty deficit assumes full contingency consumption. Two additional eight-hour weekend days could cover it, subject to dependency and resource validation. Warranty cannot be compressed to recover schedule. Human effort, unattended processing and elapsed duration are tracked separately. The detailed schedule will use activity-level dependencies, resource leveling, calculated critical path and float. Dates remain uncommitted; calibrate estimates during Increment 1.

### 5. Financial plan and business case

![Investment comparison](assets/program-plan/investment.svg)

![Annual financial model](assets/program-plan/benefits.svg)

![Cumulative financial benefit](assets/program-plan/cumulative-benefit.svg)

Year 0 represents the project investment; Years 1–5 represent full operating years after Warranty. Payback assumes uniform net benefit accrual.

| Funding responsibility | Provisional cost |
|---|---:|
| Business project funding through Warranty | $240,024.60 |
| Technology recurring support after Warranty | $39,750/year |
| Business recurring support after Warranty | $9,000/year |
| Five-year total cost of ownership | $483,774.60 |
| Five-year net financial return | ${ret:,.2f} |
| Five-year ROI* / payback | {roi:.2f}% / {investment/net:.2f} years |

* ROI — Return on Investment: (five years of net operating benefit minus initial investment) divided by initial investment.

Project estimate includes $182,020.50 labor, $18,000 infrastructure and $40,004.10 contingency. Enterprise projections use 1,876.5 conventional effort hours, an assumed 80:20 employee/contractor effort split, and five full undiscounted operating years after Warranty. Local simulation effort is separate. All amounts are hypothetical; funding allocation does not determine accounting classification. Final team allocation, infrastructure, licensing and pre-handover cost coverage require reconciliation before G2.

### 6. Program risk and governance

![Risk profile](assets/program-plan/risk-profile.svg)

Planning inventory: 24 risks, 14 assumptions (one confirmed), one issue and 14 candidate key dependencies. Target residual ratings are not demonstrated outcomes. Priority exposures include infrastructure capacity, unknown external payment outcomes and single-resource dependency; database recovery time also remains High at target residual.

Risk scores use probability × impact on a five-point scale: Low 1–4, Medium 5–9, High 10–16, Critical 17–25. Critical exposures escalate immediately; High risks are reviewed twice weekly; High issues daily; integrated governance weekly. Mandatory integrity, security and acceptance conditions cannot be waived through risk acceptance.

The Program Owner approves material scope, schedule and cost changes. The live [Governance Command Centre](../00-program-governance/GOV-001-command-centre.md) provides register-driven reporting; [approved exceptions](PLN-005-tpmo-exception-register.md) define simplified governance. The register inventory above is a planning snapshot pending publication.

### 7. Baseline conditions and approval

Planning definition approved. Execution is not authorized. Before G2, complete the integrated test strategy, activity-level work breakdown, resource-leveled schedule, financial reconciliation, published governance registers, individual requirement-to-test traceability and consolidated architecture review. Resolve the governance exception and obtain explicit Program Owner authorization.

Acceptance requires all eight resilience scenarios, mandatory requirement coverage, independent technical and business recovery evidence, financial integrity, security clearance and operational readiness at the applicable gates. Production validation and simulation removal precede the mandatory Warranty period; closure requires accepted stability and operational handover.

**Approval:** Planning definition approved by Program Owner; integrated baseline and G2 authorization pending.
'''
path=base/'PLN-001-integrated-program-plan.md'
path.write_text(md,encoding='utf-8')
for p in assets.glob('*.svg'): ET.parse(p)
print('PASS: effort, financial return, risk counts, SVG XML')
print('Risk counts:',dict(a),dict(b))
print('Markdown words:',len(md.split()))
print('Generated:',path)
print('SVG assets:',len(list(assets.glob('*.svg'))))
