from pathlib import Path
import argparse, defusedxml.ElementTree as ET
p=argparse.ArgumentParser(); p.add_argument('--apply',action='store_true'); args=p.parse_args()
root=Path('docs/02-planning'); doc=root/'PLN-004-integrated-test-strategy.md'; s=doc.read_text(); changes={}
def replace(a,b):
 global s
 if s.count(a)!=1: raise SystemExit('Unexpected baseline: '+a[:100])
 s=s.replace(a,b)
replace('**Version:** 0.1 — Consolidated review draft','**Version:** 1.1')
replace('**Status:** Strategy decisions approved; document approval and G2 alignment pending.','**Status:** Approved — December 13, 2026; G2 authorization pending.')
replace('eight operational scenarios passed','all 19 mandatory scenarios passed')
replace('per scenario (24),','per operational scenario (24),')
replace('**Cyber enhancement — strategy approved; requirements/design/effort alignment pending before G2.**','**Cybersecurity resilience — approved scope.**')
replace('| CYB10 | Destructive data incident | Contain and recover with integrity |','| CYB10 | Destructive data incident | Contain and recover with integrity |\n| CYB11 | CI/CD and deployment identity compromise | Suspend deployments, revoke credentials, assess both regions and independently restore trusted deployment |')
replace('Thresholds, repeat counts, storage and architecture pending alignment.','Minimum three valid formal SIT executions per cybersecurity scenario (33); combined with 24 operational executions, total 57. Specialist assessments, feasibility tests and retests are additional. Direct critical detection ≤5s and alert visibility ≤1s after publication; stale posture ≤10s. Record onset (known or estimated), detection, verified containment, verified remediation, recovery authorization, restoration and final clearance. Independently validate technical, business, financial and security outcomes.\n\nValidate scoped short-lived CI credentials, separate build/publish/release/deploy authorities, protected environments, untrusted workflow restrictions, runner network restrictions subject to feasibility, independent release eligibility, emergency suspension and durable CI audit. Require zero unauthorized deployments, postings or privileged actions, zero acknowledged mandatory audit loss, 100% mandatory audit evidence, release artifact verification and SBOM coverage, and zero unresolved critical vulnerabilities. Independent InfoSec clearance is mandatory. Continuous assurance ownership and evidence transfer at G6.')
replace('all 15 engineering validation areas','all 20 engineering validation areas (EV-001–020)')
replace('eight scenarios/24 valid executions','19 scenarios/57 valid executions')
replace('ongoing support |','ongoing support and continuous cybersecurity assurance |')
replace('Existing 220-hour estimate not reconciled with expanded test scope.','Approved planning estimate: ten weeks from G2 including fourteen calendar days of Warranty; 336 hours including contingency. Detailed WBS scheduling and costing remain G2 obligations. EV-016–020 cover independent alert/audit, containment, trusted pipeline, protected restoration and monitoring/recovery assurance respectively.')
replace('**Approval:** Pending Program Owner document review. Cross-artifact alignment remains a separate G2 prerequisite.','**Approval:** Program Owner approved v1.1 on December 13, 2026. Individual traceability, detailed cases and execution scheduling remain G2 prerequisites.\n\n| Version | Change |\n|---|---|\n| 1.0 | Original strategy approved |\n| 1.1 | Cybersecurity and program baseline alignment approved |')
changes[doc]=s
for name, pairs in {'security':[('Verify destination trust and financial integrity','Verify technical, business, financial and security outcomes')], 'gates':[('Integrated validation and acceptance','19 scenarios / 57 formal executions'),('14 calendar days minimum; ongoing support','14 days minimum; continuous assurance')], 'delivery':[('Independent evidence and gate recommendation','57 formal executions; independent gate evidence')]}.items():
 f=root/'assets/test-strategy'/ (name+'.svg'); t=f.read_text()
 for a,b in pairs:
  if t.count(a)!=1: raise SystemExit('Unexpected SVG baseline: '+str(f))
  t=t.replace(a,b)
 ET.fromstring(t); changes[f]=t
for f in changes:
 if args.apply and f.with_name(f.name+'.pre-v11.bak').exists(): raise SystemExit('Backup already exists: '+str(f))
for f,t in changes.items():
 print(('UPDATE ' if args.apply else 'CHECK  ')+str(f))
 if args.apply:
  f.with_name(f.name+'.pre-v11.bak').write_bytes(f.read_bytes()); f.write_text(t)
print('PASS: 19 scenarios, 57 executions, 20 feasibility areas; '+('applied' if args.apply else 'dry run'))
