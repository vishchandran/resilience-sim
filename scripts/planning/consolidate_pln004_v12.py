from pathlib import Path
import argparse, re, html, defusedxml.ElementTree as ET
p=argparse.ArgumentParser(); p.add_argument('--apply',action='store_true'); a=p.parse_args()
r=Path('docs/02-planning'); f=r/'PLN-004-integrated-test-strategy.md'; s=f.read_text(); out={}
def rep(old,new):
 global s
 if s.count(old)!=1: raise SystemExit('Unexpected baseline: '+old[:100])
 s=s.replace(old,new)
rep('**Version:** 1.1','**Version:** 1.2')
rep('**Status:** Approved — December 13, 2026; G2 authorization pending.','**Status:** v1.2 consolidation — pending Program Owner review; v1.1 approved December 13, 2026; G2 authorization pending.')
start=s.index('Test types TT-01–14:'); end=s.index('Mandatory traceability',start)
s=s[:start]+'''| Test type | Responsible function |
|---|---|
| TT-01 Functional; TT-02 Financial integrity; TT-03 Negative/boundary | Quality / Banking / Database |
| TT-04 Integration; TT-05 Resilience; TT-06 Recovery assurance | Quality / Resilience |
| TT-07 Performance; TT-09 Observability | Quality / Infrastructure / Observability |
| TT-08 Security | Information Security / Quality |
| TT-10 Deployment/configuration/schema | DevOps / Database / Quality |
| TT-11 Regression; TT-12 Usability | Quality / Business |
| TT-13 Operations; TT-14 Production readiness | SRE / Quality |

'''+s[end:]
rep('![Recovery timeline](assets/test-strategy/recovery.svg)','![Recovery timeline](assets/test-strategy/recovery.svg)\n\n![Cybersecurity recovery timeline](assets/test-strategy/cyber-recovery.svg)')
rep('Observe pools, locks, replication lag, I/O, stream backlog, gateway rejection, telemetry drops and recovery concurrency.','Measure Docker aggregate CPU and memory against allocated resources; separately record physical host pressure and per-container/service utilization, limits, throttling and hotspots. Measure free disk on the backing filesystem. Record sampling windows and peak values. Observe pools, locks, replication lag, I/O, stream backlog, gateway rejection, telemetry drops and recovery concurrency.\n\n![Performance workload](assets/test-strategy/workload.svg)')
rep('Validate scoped short-lived CI credentials,','Validate scoped short-lived CI credentials,')
needle='Continuous assurance ownership and evidence transfer at G6.'
rep(needle,needle+'''\n\n### Mandatory cybersecurity acceptance checks

These strategy checks group existing requirements; canonical requirement IDs remain in PLN-002 and are mapped in GOV-001.

| Check | Acceptance |
|---|---|
| TS-CY-01 | All eleven cyber scenarios pass with three valid executions each; all mandatory controls validated |
| TS-CY-02 | Zero unauthorized access, financial postings, privileged actions or deployments in tested scope |
| TS-CY-03 | Direct critical detection ≤5s; alert visibility ≤1s after publication; stale posture ≤10s |
| TS-CY-04 | 100% mandatory audit evidence; zero acknowledged mandatory audit loss |
| TS-CY-05 | No unsafe recovery; independent technical, business, financial and security validation |
| TS-CY-06 | 100% mandatory release verification and SBOM coverage; zero unresolved critical vulnerabilities |
| TS-CY-07 | Independent InfoSec clearance; continuous assurance ownership and evidence transferred at G6 |
''')
rep('all 20 engineering validation areas (EV-001–020), environment/data, effort/dependencies, cyber alignment','plans, owners and acceptance criteria for all 20 engineering validation areas (EV-001–020), environment/data, effort/dependencies, cyber alignment')
rep('Mandatory SIT, integrity, 19 scenarios/57 valid executions','Applicable engineering feasibility evidence, mandatory SIT, integrity, 19 scenarios/57 valid executions')
rep('Individual traceability, detailed cases and execution scheduling remain G2 prerequisites.','Individual requirements-to-test coverage mapping, ownership, planned execution windows and estimates remain G2 prerequisites. Detailed executable cases and engineering evidence are developed during Execution before the relevant tests and gates.')
rep('| 1.1 | Cybersecurity and program baseline alignment approved |','| 1.1 | Cybersecurity and program baseline alignment approved |\n| 1.2 | Presentation, acceptance checks and planning/execution boundary clarified; review pending |')
out[f]=s
D=r/'assets/test-strategy'
def svg(name,title,body,h):
 t=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {h}" role="img" aria-label="{html.escape(title)}"><rect width="640" height="{h}" rx="12" fill="#f1f5f9"/><g font-family="Arial,sans-serif" fill="#1e293b"><text x="24" y="32" font-size="22" font-weight="bold">{html.escape(title)}</text>{body}</g></svg>'
 ET.fromstring(t); out[D/(name+'.svg')]=t
def txt(x,y,t,size=16,fill='#1e293b'):
 return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}">{html.escape(t)}</text>'
def timeline(name,title,items):
 b=''; h=75+len(items)*54
 for i,(code,label) in enumerate(items):
  y=65+i*54
  if i<len(items)-1:b+=f'<path d="M44 {y+12} V{y+54}" stroke="#64748b" stroke-width="3"/>'
  b+=f'<circle cx="44" cy="{y}" r="15" fill="#315f9b"/>'+txt(36,y+5,code,12,'white')+txt(75,y+5,label,18)
 svg(name,title,b,h)
timeline('recovery','Operational recovery evidence',[('T0','Fault onset'),('T1','Detection — T1 minus T0'),('T2','Recovery initiation — T2 minus T1'),('T3','Technical restoration — T3 minus T0'),('T4','Business restoration — T4 minus T0')])
timeline('cyber-recovery','Cybersecurity recovery evidence',[(f'C{i}',v) for i,v in enumerate(['Onset — known, estimated or unknown','Detection','Verified containment','Verified remediation','Recovery authorization','Service restoration — technical and business','Final independent clearance'])])
b=''; rows=[('Unit / component',0,4),('Integration',1,4),('Security',0,5),('Resilience / performance',2,4),('UAT / OAT',4,4),('Production / Warranty',5,5)]
for i in range(6):b+=txt(260+i*59,65,f'I{i+1}',16)
for i,(label,lo,hi) in enumerate(rows):
 y=83+i*39;b+=txt(24,y+19,label,16)+f'<rect x="{250+lo*59}" y="{y}" width="{(hi-lo+1)*59-5}" height="25" rx="4" fill="#315f9b"/>'
b+=txt(24,337,'Indicative windows; detailed WBS scheduling pending.',15);svg('delivery','Integrated testing by increment',b,355)
b='';
for i,(label,v) in enumerate([('Balance',40),('History',25),('GMT',20),('Wire',15)]):
 y=65+i*48;b+=txt(24,y+20,label)+f'<rect x="160" y="{y}" width="{v*9}" height="26" rx="4" fill="#315f9b"/>'+txt(170+v*9,y+19,str(v)+'%')
svg('workload','Performance workload mix',b,270)
timeline('security','Security assessment and clearance',[('1','Engineering scans and control tests'),('2','Specialist assessment and penetration testing'),('3','Remediation and independent retest'),('4','Containment and trusted recovery validation'),('5','Independent InfoSec clearance')])
b=''
for i,(g,label) in enumerate([('G2','Approve coverage and validation plans'),('G3','57 executions; applicable feasibility evidence'),('G4','Trusted release and security clearance'),('G5','Production validation and privilege removal'),('G6','14 days minimum; assurance handover')]):
 y=60+i*49;b+=f'<rect x="24" y="{y}" width="52" height="34" rx="4" fill="#315f9b"/>'+txt(36,y+23,g,17,'white')+txt(91,y+23,label,17)
svg('gates','Lifecycle acceptance evidence',b,320)
for path in out:
 if a.apply and path.exists() and path.with_name(path.name+'.pre-v12.bak').exists():raise SystemExit('Backup exists: '+str(path))
for path,t in out.items():
 print(('UPDATE ' if a.apply else 'CHECK ')+str(path))
 if a.apply:
  if path.exists():path.with_name(path.name+'.pre-v12.bak').write_bytes(path.read_bytes())
  path.write_text(t,encoding='utf-8')
print('PASS: baseline anchors and six SVG XML documents validated; visual rendering not certified')
