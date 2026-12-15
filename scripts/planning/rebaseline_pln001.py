from pathlib import Path
import argparse, defusedxml.ElementTree as ET
from html import escape
p=argparse.ArgumentParser(); p.add_argument('--apply',action='store_true'); args=p.parse_args()
base=Path('docs/02-planning'); doc=base/'PLN-001-integrated-program-plan.md'; s=doc.read_text(); old=s

def replace(a,b):
 global s
 if s.count(a)!=1: raise SystemExit('Expected exactly one match: '+a[:100])
 s=s.replace(a,b)
replace('**Version:** 0.1 · **Date:** 2026-12-13 · **Status:** Planning definition approved; baseline pending','**Version:** 0.2 · **Date:** 2026-12-13 · **Status:** Rebaseline approved; G2 validation pending')
replace('11 / 6 / 109','11 / 6 / 109 original; revised inventory pending')
replace('| 8 weeks |','| 10 weeks |'); replace('220h / 44h','280h / 56h')
replace('and eight resilience scenarios','and 19 resilience scenarios (8 operational, 11 cybersecurity), with 57 formal executions')
replace('All 8 scenarios','All 19 scenarios'); replace('$133,500 hypothetical','$163,500 hypothetical')
replace('Eight scenarios validated','All 19 scenarios validated'); replace('all eight resilience scenarios','all 19 resilience scenarios')
replace('independent technical and business recovery evidence','independent technical, business, financial and security recovery evidence')
replace('Contract-first design,','Cybersecurity extends existing workstreams and services; no new workstream or permanent microservice is planned. Independent security clearance and continuous assurance remain mandatory. Contract-first design,')
a=s.index('Total modeled effort'); b=s.index('### 5.',a)
s=s[:a]+'''Total modeled effort is 336h (280h base plus 56h contingency) against 400h gross ten-week capacity. Eight weeks precede the mandatory two-week Warranty.

![Capacity constraint](assets/program-plan/capacity.svg)

The pre-Warranty capacity is 320h; at least 16h of the total planned effort must fall within Warranty to fit without weekend work. Actual phase allocation and resource leveling remain pending. Warranty cannot be compressed. Track human effort, unattended processing and elapsed duration separately; calibrate estimates during Increment 1.

'''+s[b:]
a=s.index('| Funding responsibility'); b=s.index('### 6.',a)
s=s[:a]+'''| Financial measure | Approved planning estimate |
|---|---:|
| Business project funding through Warranty | $280,000 |
| Combined Technology and Business recurring support | $55,000/year |
| Annual gross benefit | $163,500 |
| Annual net benefit | $108,500 |
| Five-year total cost of ownership | $555,000 |
| Five-year net financial return | $262,500 |
| Five-year ROI* / payback | 93.75% / 2.58 years |

* ROI — Return on Investment: (five years of net operating benefit minus initial investment) divided by initial investment.

All amounts are hypothetical. The incremental $30,000 annual cybersecurity benefit requires non-overlapping loss-category validation in INI-002. The $280,000 L2 estimate includes contingency; team effort, labor and infrastructure breakdown, and recurring Technology/Business funding split remain subject to G2 reconciliation. Local simulation effort is separate from enterprise costing. The historical L0 estimate is not a like-for-like comparison after scope expansion.

'''+s[b:]
replace('Planning inventory:','Historical pre-cybersecurity planning inventory:')
replace('Planning definition approved. Execution is not authorized.','Rebaseline approved on December 13, 2026. Overall program RAG remains Green. Execution is not authorized.')
replace('consolidated architecture review','alignment with the approved architecture and revised scenario coverage')
replace('**Approval:** Planning definition approved by Program Owner; integrated baseline and G2 authorization pending.','**Approval:** Revised planning estimates approved by Program Owner on December 13, 2026; detailed baseline validation and G2 authorization pending.')
assets=base/'assets/program-plan'; outputs={doc:s}
def chart(name,title,rows,maximum):
 h=65+len(rows)*62; parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 {h}" role="img" aria-label="{escape(title)}">',f'<rect width="560" height="{h}" rx="12" fill="#F5F8FC"/>',f'<text x="20" y="30" font-size="19" font-weight="bold" fill="#172B42">{escape(title)}</text>']
 for i,(label,v,display) in enumerate(rows):
  y=57+i*62; parts += [f'<text x="20" y="{y}" font-size="15" fill="#172B42">{escape(label)}</text>',f'<text x="540" y="{y}" text-anchor="end" font-size="15" font-weight="bold" fill="#172B42">{escape(display)}</text>',f'<rect x="20" y="{y+10}" width="520" height="16" rx="4" fill="#DCE5EF"/>',f'<rect x="20" y="{y+10}" width="{520*v/maximum:.2f}" height="16" rx="4" fill="#355C80"/>']
 outputs[assets/name]='\n'.join(parts+['</svg>'])+'\n'
chart('roadmap.svg','Delivery windows after G2',[('Pre-Warranty delivery',8,'8 weeks'),('Mandatory Warranty',2,'2 weeks')],10)
chart('capacity.svg','Overall delivery capacity',[('Gross capacity',400,'400h'),('Base effort',280,'280h'),('Effort including contingency',336,'336h')],400)
chart('investment.svg','Hypothetical project investment',[('Historical L0 estimate',410000,'$410,000'),('Revised L2 estimate',280000,'$280,000')],410000)
chart('benefits.svg','Annual financial model',[('Gross benefit',163500,'$163,500'),('Recurring cost',55000,'$55,000'),('Net operating benefit',108500,'$108,500')],163500)
parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 310" role="img" aria-label="Cumulative net financial return">','<rect width="560" height="310" rx="12" fill="#F5F8FC"/>','<text x="20" y="30" font-size="19" font-weight="bold" fill="#172B42">Cumulative net financial return</text>','<line x1="280" y1="48" x2="280" y2="270" stroke="#64748B"/>']
for i in range(6):
 v=i*108500-280000; y=55+i*36; w=abs(v)/280000*145; parts += [f'<text x="20" y="{y+14}" font-size="14" fill="#172B42">Year {i}</text>',f'<rect x="{280-w if v<0 else 280:.2f}" y="{y}" width="{w:.2f}" height="18" rx="3" fill="{"#64748B" if v<0 else "#40846D"}"/>',f'<text x="540" y="{y+14}" text-anchor="end" font-size="14" fill="#172B42">{"−" if v<0 else "+"}${abs(v):,}</text>']
outputs[assets/'cumulative-benefit.svg']='\n'.join(parts+['<text x="20" y="295" font-size="14" fill="#172B42">Payback: 2.58 years after Warranty</text>','</svg>'])+'\n'
for path,data in outputs.items():
 if not path.is_file(): raise SystemExit(f'Missing {path}')
 if path.suffix=='.svg': ET.fromstring(data)
 if args.apply and path.with_name(path.name+'.v01.bak').exists(): raise SystemExit(f'Backup already exists: {path}')
for path,data in outputs.items():
 print(('Updating ' if args.apply else 'Would update ')+str(path))
 if args.apply:
  path.with_name(path.name+'.v01.bak').write_bytes(path.read_bytes()); path.write_text(data,encoding='utf-8')
print('PASS: 336h; 19 scenarios; 57 executions; ROI 93.75%; payback 2.58 years. WBS and benefit validation pending.')
