#!/usr/bin/env python3
"""Prepare v0.4 review candidate from exact v0.3; no git operations."""
from pathlib import Path
import re, argparse, hashlib

# Mandatory validation remains active under Python -O.
def _require_condition(condition, message=None):
    if not condition:
        if message is None:
            raise AssertionError()
        raise AssertionError(message())

p=argparse.ArgumentParser(); p.add_argument('--root',type=Path,default=Path.cwd()); p.add_argument('--apply',action='store_true'); a=p.parse_args()
f=a.root/'docs/02-planning/PLN-003-architecture-and-design.md'; s=f.read_text(); _require_condition(('Version:** 0.3 (review candidate)' in s), lambda: ('Expected v0.3 baseline'))
original=s
blocks={}
for m in re.finditer(r'#### Cybersecurity amendment — section 2\.(\d+)\n\n(.*?)(?=\n### 2\.|\Z)',s,re.S): blocks[int(m[1])]=m[2].strip()
_require_condition((len(blocks) == 12), None)
s=re.sub(r'\n---\n\n#### Cybersecurity amendment — section 2\.\d+\n\n.*?(?=\n### 2\.|\Z)','\n\n',s,flags=re.S)
def insert(anchor,body):
 global s
 _require_condition((s.count(anchor) == 1), lambda: (anchor))
 s=s.replace(anchor,anchor+'\n\n'+body+'\n',1)
def before(anchor,body):
 global s
 _require_condition((s.count(anchor) == 1), lambda: (anchor))
 s=s.replace(anchor,body+'\n\n'+anchor,1)
def cy(n):
 for b in blocks.values():
  m=re.search(r'##### CY-%02d — .*?(?=\n##### |\Z)'%n,b,re.S)
  if m:return m[0].strip()
 raise ValueError(n)
# Insert at the relevant existing design subsections, not at section tails.
for anchor,nums in [('### 2.2 Service Architecture',[1]),('#### 2.3.9 Common transaction lifecycle',[9]),('#### 2.4.7 Financial reconciliation and discrepancy recovery',[12]),('#### 2.5.3 Horizontal scaling and capacity management',[2,8]),('#### 2.6.4 Independent technical and business recovery',[7,10,11]),('### 2.7 Observability Architecture',[13]),('#### 2.7.4 Availability, SLO and error-budget architecture',[5,6]),('#### 2.8.2 Workload generation architecture',[14,15,16]),('#### 2.9.2 Network security and service communication',[3]),('#### 2.9.3 Secrets, data protection and credential management',[4]),('### 2.10 Deployment, CI/CD & Configuration Management Architecture',[20]),('#### 2.10.2 Controlled deployment and rollback',[17,18,19]),('#### 2.12.1 Architecture decision register',[21])]:
 before(anchor,'\n\n'.join(cy(n) for n in nums))
insert('#### 2.2.1 Logical architecture',blocks[2])
insert('#### 2.3.9 Common transaction lifecycle','Containment preserves financial state: before reservation reject or suspend; after reservation preserve until authoritative determination; after debit preserve submission intent; unknown outcome requires verification, not resend or refund; confirmed failure permits authorized idempotent compensation; confirmed success completes accounting. Suspected unauthorized postings require investigation.')
insert('#### 2.4.6 Database replication, durability and failover','Protected recovery: restrict affected writes, verify a trusted backup point, restore in isolation, reconstruct acknowledged transactions from independently trusted evidence, reconcile financial and security integrity, and obtain independent authorization before enabling writes. Failed or unknown mandatory checks block recovery.')
insert('#### 2.5.2 Network architecture and trust boundaries','Targeted containment requires removal from routing, inbound and outbound isolation, scoped credential revocation and termination of existing connections. Independently verify containment and remaining capacity. EV-017 validates the Compose mechanism; no unrestricted Docker socket.')
insert('#### 2.6.3 Automated and manual recovery','Routine policy denial may be automatic; disruptive cyber containment and cyber recovery require human authorization. Security Assurance recommends, Security Approver authorizes, Operational Control executes allowlisted actions and independent evidence verifies the outcome.')
insert('#### 2.8.5 Removal of the temporary testing runtime','Permanent security posture, incident management, authorized containment, independent audit and continuous assurance remain after testing runtime removal.')
s=s.replace('0.3 (review candidate)','0.4 (consolidated review candidate)',1).replace('<!-- CYBER-AMENDMENT-V03 -->','<!-- CYBER-CONSOLIDATION-V04 -->').replace('**Amendment notice:** The cybersecurity additions below govern affected design where explicitly stated. Historical v0.2 approval records remain historical; they do not establish v0.3 publication or validation. Individual conflict reconciliation is pending.','**Review notice:** Consolidated logical design; current document approval, visual review, individual requirements mapping and G2 remain pending. Historical approvals are preserved.')
s=s.replace('#### 2.3.18 Requirements alignment and open action','#### 2.3.18 Requirements alignment').replace('The requirements baseline must be updated to reflect this approved\nfinancial lifecycle, acknowledgement semantics, compensation,\nreconciliation and associated acceptance criteria before G2.','PA-001 was completed in PLN-002 v1.1 per Program Owner confirmation; verify the published baseline before closing the governance record.').replace('PA-001 remains open for alignment of the requirements baseline\nwith the approved financial lifecycle.','PA-001 financial lifecycle alignment completed; publication verification remains a governance check.').replace('require alignment through Planning Action PA-001.','were aligned through Planning Action PA-001; verify the published baseline.')
s=s.replace('7.75 GiB / 7,936 MiB','7,934.289 MiB (8,319,705,088 bytes)').replace('Approximately 112 GB','86 GiB available (December 13, 2026)').replace('| Docker CPU allocation | 8 CPUs |','| Physical logical CPUs | 8 |\n| Docker CPU allocation | 8 CPUs (previous baseline; reconfirm) |').replace('| Physical memory | 16 GB |','| Physical memory | 16 GiB (verified) |')
s=s.replace('7,936','7,934.289').replace('1,792','1,793.711').replace('1,120','1,118.289')
s=s.replace('| **Total estimated runtime** | **6,816** | **85.9%** |','| Cybersecurity incremental allocation | 416 | 5.2% |\n| **Total estimated runtime** | **7,232** | **91.1%** |').replace('| **Remaining estimated headroom** | **1,118.289** | **14.1%** |','| **Remaining estimated headroom** | **702.289** | **8.9%** |')
s=s.replace('Provisional utilization 91.1%, headroom 704 MiB; exceeds 90% peak and 80% normal targets. Reduce at least 90 MiB for peak and 884 MiB for normal using whole-MiB limits.','Provisional utilization 91.1%, headroom 702.289 MiB; exceeds 90% peak and 80% normal targets. Reduce at least 92 MiB for peak and 885 MiB for normal using whole-MiB limits.')
start=s.index('The optimized estimate of 6,816 MiB represents'); end=s.index('The narrow estimated margin',start)
s=s[:start]+'''The revised estimate is 7,232 MiB (91.1%); actual consumption is unmeasured.

| Measure | MiB |
|---|---:|
| Normal limit (whole MiB) | 6,347 |
| Peak limit (whole MiB) | 7,140 |
| Revised estimate | 7,232 |
| Reduction for normal | 885 |
| Reduction for peak | 92 |

Additional cybersecurity storage is provisionally 20 GB (18.6 GiB). With a conservative 20 GiB free reserve, 47.4 GiB remains before other allocations.

'''+s[end:]
# Preserve historical approval tables; add current disposition separately.
before('#### 2.12.3 Architecture risks, assumptions and dependencies',cy(22).split('##### Additional engineering validations')[0].strip()+'\n\n19 mandatory scenarios: 8 operational and 11 cybersecurity; 3 valid executions each, 57 total excluding invalid runs and retests. Individual requirement mapping belongs in GOV-001.')
before('#### 2.12.5 Architecture approval and publication',blocks[12].split('##### Additional engineering validations')[1].split('##### Amendment review conditions')[0].strip().join(['##### Additional engineering validations\n','']))
s += '\n\n##### Current v0.4 review disposition\n\nHistorical v0.2 approval above is not current publication evidence. CON-01 consistency, CON-03 individual trace, CON-04 risks, CON-05 delivery baseline and CON-06 validation planning remain open. CON-02 PA-001 completed per owner; verify publication. CON-07 CYB-11 requirements alignment and CON-08 visual/reference consistency remain open. G2 not authorized.\n'
# Explicit individual candidate-to-existing or proposed new decision mapping.
groups={1:[1],35:[2,41,42,43,44,45,46,48],30:[3,4,15,16],38:[5,24,27,31,47],23:[6,25],29:[7,32,33,34,35,36,37,38,40],41:[8,9],42:[10,11,12,14,26],40:[13],44:[17,30+0] if False else [17,28,29],32:[18,19,20,21,22,23],12:[],25:[],45:[49,50,51,52,53,54,55,56,58,59],47:[],49:[69,70,71],50:[72,73,76],51:[74,75],28:[60],52:[39],53:[30,57],54:[61,62,63,64,65,66,67,68]}
# 28 is financial preservation, 29 independent verification, retain explicit review of mapping.
lookup={i:k for k,ids in groups.items() for i in ids}; _require_condition((set(lookup) == set(range(1, 77))), lambda: (set(range(1, 77)) - set(lookup)))
labels='''Four planes|Logical assurance module|Reuse observability|Async detection|OCS execution|Explicit access|Independent assurance|Local JWT|Durable revocation|Service authorization|Unique instance identity|Targeted revoke and terminate|Workforce permissions|Distributed prevention|Reuse telemetry|Structured events|Durable audit|Direct and correlated detection|Versioned rules|Incident grouping|Independent alert delivery|Unknown monitoring|CI events|Targeted containment|Inbound and outbound isolation|Revoke and terminate connections|Human authorization|Preserve financial state|Independent containment verification|Emergency CI suspension|Allowlisted OCS|Security readiness|Failed or unknown blocks|InfoSec authorization|Four assurance dimensions|Separate authorization and clearance|Cyber timing|Shared dependency assessment|Protected restoration|Zero loss and integrity|Six modules|Persistent posture|Independent statuses|Restricted drilldown|REST/SSE reuse|Existing persistence|Independent execution and audit|Business impact|Integrated assessments|Immutable artifact|SBOM|Digest signature provenance|Separate permissions|Short-lived credentials|Independent eligibility|Protected workflows|Emergency suspension|CI events|Inventory trace|CYB-11|Continuous assurance|Inventory|Periodic and event assessments|Versioned policies|Formal change|Independent validation|Lifecycle trace|G6 transfer|Reuse|On-demand scans|No extra permanent containers|Retain targets|Storage|Five validations|Rebaseline|Single host limitation'''.split('|');_require_condition((len(labels) == 76), None)
reg='##### Cybersecurity decision reconciliation — review candidate\n\nOriginal ADR IDs retained. Proposed extensions and new ADR-052–054 require final review; this crosswalk is not implementation evidence.\n\n| Candidate | Decision | Canonical reference |\n|---|---|---|\n'+''.join(f'| CY-ADR-{i:02d} | {labels[i-1]} | ADR-{lookup[i]:03d} |\n' for i in range(1,77))+'\nProposed new ADR-052: protected restoration; ADR-053: emergency release suspension; ADR-054: continuous security assurance.\n'
before('#### 2.12.2 Requirements traceability',reg)
_require_condition((len(re.findall('^### 2\\.\\d+ ', s, re.M)) == 12), None)
_require_condition((all((f'CY-{i:02d}.svg' in s for i in range(1, 23)))), None)
refs=re.findall(r'!\[[^\]]*\]\(([^)]+\.svg)\)',s); missing=[x for x in refs if not (f.parent/x).exists()]
print('Source SHA256:',hashlib.sha256(original.encode()).hexdigest()); print('SVG references:',len(refs),'missing:',len(missing)); print('76 candidate mappings; 12 sections; 22 cyber references retained. Visual review and canonical ADR wording still pending.')
if a.apply:
 backup=f.with_suffix('.md.v03-backup'); _require_condition((not backup.exists()), lambda: (backup)); backup.write_text(original); f.write_text(s); print('Written:',f,'Backup:',backup)
else: print('Dry run only; use --apply to write review candidate.')
