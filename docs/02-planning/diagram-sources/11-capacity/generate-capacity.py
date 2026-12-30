from pathlib import Path
from xml.sax.saxutils import escape
import sys

src = Path(sys.argv[1])

INK = "#172033"
MUTED = "#475569"
LINE = "#CBD5E1"
BLUE = "#2563EB"
TEAL = "#0D9488"
PURPLE = "#9333EA"
SLATE = "#64748B"
CYAN = "#0891B2"
GREEN = "#15803D"
AMBER = "#B45309"
RED = "#B91C1C"

# Approved provisional component estimates.
# Primary, standby, shared instances, MiB per instance.

apps = [
    ("Global Router", 0, 0, 1, 32),
    ("Regional Load Balancer", 1, 1, 0, 32),
    ("API Gateway", 2, 1, 0, 64),
    ("Internal Load Balancer", 1, 1, 0, 32),
    ("CIAM", 1, 1, 0, 96),
    ("GMT Service", 2, 1, 0, 96),
    ("Wire Service", 2, 1, 0, 96),
    ("Account and Ledger", 2, 1, 0, 96),
    ("Compliance", 1, 1, 0, 96),
    ("Fraud and Risk", 1, 1, 0, 96),
    ("FX and Pricing", 1, 1, 0, 96),
    ("Reconciliation", 1, 1, 0, 96),
    ("GMT Network Simulator", 0, 0, 1, 96),
    ("Wire Network Simulator", 0, 0, 1, 96),
]

data = [
    ("PostgreSQL primaries", 10, 96),
    ("PostgreSQL replicas", 7, 96),
    ("Redis instances", 2, 64),
]

obs = [
    ("OpenTelemetry Collector", 1, 128),
    ("Prometheus", 1, 256),
    ("Loki", 1, 256),
    ("Tempo", 1, 256),
    ("Grafana", 1, 512),
    ("Alertmanager", 1, 64),
    ("SLO Engine", 1, 128),
    ("Exporters and watchdog allocation", 1, 128),
]

ops = [
    ("Customer Banking Frontend", 1, 32),
    ("Command Centre Frontend", 1, 32),
    ("Command Centre Backend", 1, 128),
    ("Operational Control Service", 1, 128),
    ("Deployment Controller", 1, 64),
    ("Workload Controller", 1, 64),
    ("Experiment Controller", 1, 64),
    ("k6 runner", 1, 256),
    ("Toxiproxy", 1, 64),
]

budget = 7934.289
initial = 9728

app_total = sum((p+s+h)*m for _,p,s,h,m in apps)
data_total = sum(n*m for _,n,m in data)
obs_total = sum(n*m for _,n,m in obs)
ops_total = sum(n*m for _,n,m in ops)
runtime = 512

groups = [
    ("Banking and routing", app_total, BLUE),
    ("Data and messaging", data_total, CYAN),
    ("Observability", obs_total, TEAL),
    ("Operations and testing", ops_total, PURPLE),
    ("Runtime and security", runtime, SLATE),
]

total = sum(v for _,v,_ in groups)
headroom = round(budget-total, 3)

assert app_total == 2368
assert data_total == 1760
assert obs_total == 1728
assert ops_total == 832
assert total == 7200
assert headroom == 734.289

primary = sum(p for _,p,s,h,m in apps)
standby = sum(s for _,p,s,h,m in apps)
shared = sum(h for _,p,s,h,m in apps)

assert (primary, standby, shared) == (15,11,3)

def rect(x,y,w,h,fill,stroke="none",r=5):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
        f'rx="{r}" fill="{fill}" stroke="{stroke}"/>'
    )

def text(x,y,value,size=17,color=INK,bold=False,anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" '
        f'fill="{color}" font-weight="{700 if bold else 400}" '
        f'text-anchor="{anchor}">{escape(str(value))}</text>'
    )

def start(title, subtitle, height):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 760 {height}" width="760" height="{height}" role="img">',
        f'<title>{escape(title)}</title>',
        '<g font-family="Arial, Helvetica, sans-serif">',
        rect(0,0,760,height,"#FFFFFF",r=0),
        text(28,42,title,25,INK,True),
        text(28,70,subtitle,16,MUTED),
    ]

def save(name,p):
    p.append("</g></svg>")
    (src/name).write_text("\n".join(p))

# CAP-02: Separate label and bar positions.
# No numerical labels are drawn inside the bars.

p = start(
    "Memory feasibility",
    "Provisional design estimates - MiB",
    420
)

scale = 704/initial

for i,(label,value,color) in enumerate([
    ("Initial architecture estimate",initial,RED),
    ("Docker memory allocation",budget,SLATE),
    ("Optimized architecture estimate",total,BLUE),
]):
    y = 115+i*85

    p.append(text(28,y,label,18,INK,True))
    p.append(text(732,y,f"{value:,} MiB",18,INK,True,"end"))
    p.append(rect(28,y+14,704,22,"#E2E8F0"))
    p.append(rect(28,y+14,value*scale,22,color))

p.append(rect(28,360,704,38,"#DCFCE7"))
p.append(text(
    42,385,
    f"Estimated headroom: {headroom:,} MiB ({headroom/budget*100:.1f}%)",
    18,GREEN,True
))

save("CAP-02-memory-feasibility.svg",p)

# CAP-03: Runtime distribution.

p = start(
    "Runtime memory allocation",
    f"Optimized provisional estimate - {total:,} MiB",
    660
)

for i,(label,value,color) in enumerate(groups):
    y = 115+i*82

    p.append(text(28,y,label,18,INK,True))
    p.append(text(
        732,y,
        f"{value:,} MiB",
        18,INK,True,"end"
    ))

    p.append(rect(28,y+14,704,20,"#E2E8F0"))
    p.append(rect(28,y+14,704*value/budget,20,color))

p.append(text(28,550,"Total allocated estimate",18,INK,True))
p.append(text(732,550,f"{total:,} MiB",18,INK,True,"end"))

p.append(rect(28,570,704,28,"#E2E8F0"))

x = 28
for label,value,color in groups:
    w = 704*value/budget
    p.append(rect(x,570,w,28,color,r=0))
    x += w

p.append(text(28,630,f"Utilization: {total/budget*100:.1f}%",17,INK,True))
p.append(text(732,630,f"Headroom: {headroom:,} MiB",17,GREEN,True,"end"))

save("CAP-03-runtime-memory-distribution.svg",p)

# CAP-04: Regional application instance allocation.

p = start(
    "Regional application allocation",
    "Provisional active-passive deployment",
    820
)

p.append(rect(28,94,704,55,"#F1F5F9"))
p.append(text(42,128,"Component",17,INK,True))
p.append(text(480,128,"Active",16,INK,True,"middle"))
p.append(text(580,128,"Standby",16,INK,True,"middle"))
p.append(text(690,128,"Shared",16,INK,True,"middle"))

for i,(name,a,b,c,memory) in enumerate(apps):
    y = 154+i*40

    if i%2 == 0:
        p.append(rect(28,y,704,40,"#F8FAFC",r=0))

    p.append(text(42,y+26,name,17,INK))
    p.append(text(480,y+26,a,18,BLUE,True,"middle"))
    p.append(text(580,y+26,b,18,PURPLE,True,"middle"))
    p.append(text(690,y+26,c,18,SLATE,True,"middle"))

p.append(rect(28,730,704,48,"#DBEAFE"))
p.append(text(42,760,"Total instances",18,INK,True))
p.append(text(480,760,primary,20,BLUE,True,"middle"))
p.append(text(580,760,standby,20,PURPLE,True,"middle"))
p.append(text(690,760,shared,20,SLATE,True,"middle"))

p.append(text(28,802,"Banking and routing allocation: 2,368 MiB",16,MUTED))

save("CAP-04-regional-instance-allocation.svg",p)

# Generate component inventory tables from the same estimates.

md = []

md.append("##### Banking and routing instance allocation\n\n")
md.append(
    "| Component | Active | Standby | Shared | MiB per instance | Total MiB |\n"
    "|---|---:|---:|---:|---:|---:|\n"
)

for name,a,b,c,m in apps:
    md.append(
        f"| {name} | {a} | {b} | {c} | {m} | {(a+b+c)*m} |\n"
    )

md.append(
    f"| **Total** | **{primary}** | **{standby}** | "
    f"**{shared}** | — | **{app_total:,}** |\n\n"
)

def inventory(title,rows):
    md.append(f"##### {title}\n\n")
    md.append(
        "| Component | Allocation units | MiB per unit | Total MiB |\n"
        "|---|---:|---:|---:|\n"
    )

    for name,n,m in rows:
        md.append(f"| {name} | {n} | {m} | {n*m} |\n")

    subtotal = sum(n*m for _,n,m in rows)
    md.append(f"| **Subtotal** | — | — | **{subtotal:,}** |\n\n")

inventory("Data and messaging allocation",data)
inventory("Observability allocation",obs)
inventory("Operational and testing allocation",ops)

md.append("##### Consolidated provisional allocation\n\n")
md.append(
    "| Runtime category | Estimated MiB | Share of Docker allocation |\n"
    "|---|---:|---:|\n"
)

for name,value,color in groups:
    md.append(
        f"| {name} | {value:,} | {value/budget*100:.1f}% |\n"
    )

md.append(
    f"| **Total estimated runtime** | **{total:,}** | "
    f"**{total/budget*100:.1f}%** |\n"
    f"| **Remaining estimated headroom** | **{headroom:,}** | "
    f"**{headroom/budget*100:.1f}%** |\n"
    f"| **Docker allocation** | **{budget:,}** | **100%** |\n\n"
)

(src/"capacity-inventory.md").write_text("".join(md).rstrip() + "\n")

print("Three native SVG capacity diagrams generated.")
print("Component inventory and arithmetic validated.")
print(f"Estimated runtime: {total:,} MiB")
print(f"Estimated headroom: {headroom:,} MiB")
