#!/usr/bin/env python3
"""Targeted textual consistency pass; no publication or visual certification."""
import argparse, pathlib, re, hashlib

# Mandatory validation remains active under Python -O.
def _require_condition(condition, message=None):
    if not condition:
        if message is None:
            raise AssertionError()
        raise AssertionError(message())

p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');a=p.parse_args()
root=pathlib.Path('docs/02-planning'); f=root/'PLN-003-architecture-and-design.md'; ref=root/'assets/architecture/09-security/security-interaction-reference.md'
s=f.read_text(); t=ref.read_text(); original=s
_require_condition(('CYBER-CONSOLIDATION-V04' in s and 'FINAL-CONSISTENCY-V04' not in s), None)
updates={1:'Four-plane architecture with removable testing runtime and cross-cutting cybersecurity',25:'Operational and security-readiness-gated automatic and authorized manual failover',28:'Eight operational and eleven cybersecurity scenarios; 57 valid formal executions',29:'Independent technical, business, financial and security recovery assurance',32:'Event-driven operational and cybersecurity detection, correlation and alerting',35:'Six-module Command Centre with persistent security posture and logical Security Assurance',38:'Permanent Operational Control Service with authorized targeted containment',41:'Local JWT validation, trusted JWKS and durable distributed session revocation',42:'TLS, instance-specific mutual TLS identity, scoped authorization and targeted credential revocation',44:'Independently protected durable mandatory security and operational audit',45:'Trusted GitHub CI/CD, immutable artifacts, separated identities and independent release verification',50:'Provisional optimized resource allocation including cybersecurity overhead',51:'Incremental capacity benchmarking and remediation including security overhead'}
for n,v in updates.items():
 s,count=re.subn(r'(\| ADR-%03d \| )[^|]+(\|)'%n,lambda m:m[1]+v+' '+m[2],s);_require_condition((count == 1), lambda: ((n, count)))
s=s.replace('| 10 | All eight resilience scenarios |','| 10 | All 19 operational and cybersecurity scenarios |')
s=s.replace('All eight scenarios remain mandatory.','All eight operational scenarios remain mandatory, alongside eleven cybersecurity scenarios.')
s=s.replace('All eight resilience scenarios remain mandatory','All eight operational resilience scenarios remain mandatory')
s=s.replace('##### Planning actions','##### Planning actions — current status',1).replace('| PA-001 | Align PLN-002 with approved financial lifecycle and related architecture refinements | Program Owner | Before G2 |','| PA-001 | Financial lifecycle alignment completed per Program Owner; verify published baseline | Program Owner | Completed; verification pending |')
s=s.replace('##### PA-001 requirements alignment scope','##### PA-001 historical requirements alignment scope')
s=s.replace('##### Conditions for final approval','##### Conditions for final approval — historical v0.2 record',1)
anchor='All conditions must be addressed before final architecture\napproval at G2 Planning Baseline Review.'
_require_condition((anchor in s), None)
s=s.replace(anchor,anchor+'\n\n##### Current v0.4 approval conditions\n\n| ID | Condition | Status |\n|---|---|---|\n| CON-01 | Technical and diagram consistency | Open |\n| CON-02 | PA-001 financial alignment | Completed per owner; publication verification pending |\n| CON-03 | Individual traceability | Open |\n| CON-04 | Integrated architecture and cyber risks | Open |\n| CON-05 | Delivery and financial rebaseline | Open |\n| CON-06 | EV-001–020 validation planning | Open |\n| CON-07 | PLN-002 CYB-11 alignment | Open |\n| CON-08 | Visual and reference consistency | Open |',1)
s=s.replace('<!-- CYBER-CONSOLIDATION-V04 -->','<!-- CYBER-CONSOLIDATION-V04 -->\n<!-- FINAL-CONSISTENCY-V04 -->')
# Explicit cross-reference to approved controls, without claiming original diagrams updated.
notes={'04':'CIAM revokes session and refresh credentials; durable revocation reaches every eligible gateway. New gateways synchronize before serving; stale state restricts affected authenticated operations. See CY-03.', '05':'Local JWT/JWKS validation also checks current local revocation state. See CY-03.', '08':'Disruptive containment requires scoped, expiring authorization; OCS independently validates and executes allowlisted actions. See CY-07.', '11':'Unique certificate and private key per instance; service authorization remains independent of mTLS. See CY-04.', '18':'Restore a verified trusted recovery point in isolation; reconstruct acknowledged transactions and reconcile before writes. Block if verification fails. See CY-12.', '19':'Targeted revocation includes termination of existing affected connections and independent verification. See CY-08.', '20':'Direct and correlated security detection, independent critical alerts and Unknown stale evidence. See CY-05 and CY-06.'}
for n,note in notes.items():
 pattern=r'(?m)^### SEC-'+n+r' — [^\n]+\n';t,count=re.subn(pattern,lambda m:m[0]+'\n**Current cybersecurity extension:** '+note+'\n',t);_require_condition((count == 1), lambda: (n))
_require_condition((len(re.findall('^### 2\\.\\d+ ', s, re.M)) == 12), None)
_require_condition((len(re.findall('^\\| CY-ADR-\\d+ \\|', s, re.M)) == 76), None)
for path,data in [(f,s),(ref,t)]:
 print(('UPDATE' if a.apply else 'WOULD UPDATE'),path)
 if a.apply:
  backup=path.with_suffix(path.suffix+'.pre-final-consistency.bak');_require_condition((not backup.exists()), None);backup.write_bytes(path.read_bytes());path.write_text(data)
print('PASS: 12 sections, 76 crosswalk rows; textual corrections only. SVG redesign and rendering remain pending. Do not publish yet.')
