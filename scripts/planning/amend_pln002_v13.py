from pathlib import Path
import argparse, defusedxml.ElementTree as ET
from functools import partial
from html import escape as html_escape

escape = partial(html_escape, quote=False)
p=argparse.ArgumentParser(); p.add_argument('--apply',action='store_true'); a=p.parse_args()
root=Path('docs/02-planning'); md=root/'PLN-002-requirements-specification.md'; val=root/'assets/cyber-validation.svg'; supply=root/'assets/cyber-supply.svg'
def replace(s,old,new):
    if s.count(old)!=1: raise SystemExit('Expected exactly one baseline match: '+old)
    return s.replace(old,new)
s=md.read_text(); v=val.read_text(); old_supply=supply.read_text()
s=replace(s,'| Version | 1.2 |','| Version | 1.3 |')
s=replace(s,'| Status | Cybersecurity requirements approved; consolidated artifact pending review; engineering validation pending |','| Status | Approved by Program Owner on 2026-12-13; engineering validation and G2 traceability pending |')
row='| CYB-10 | Destructive data incident: contain, preserve evidence and validate integrity. |'
s=replace(s,row,row+'\n| CYB-11 | CI/CD and deployment identity compromise: detect unauthorized workflow or deployment activity using isolated synthetic credentials; independently suspend deployment, revoke affected credentials, preserve audit evidence, assess artifacts and both logical regions, restore trusted deployment capability and independently verify security, technical, business and financial integrity before authorized resumption. |')
s=replace(s,'30 additional executions, 54 combined minimum','33 additional executions, 57 combined minimum (19 scenarios: 8 operational and 11 cyber)')
row='| SSC-14 | Support controlled restoration to verified trusted releases. |'
controls=['Use short-lived, scoped CI/CD credentials.','Separate build, publish, release and deployment authorities.','Protect production deployment environments.','Prevent untrusted workflows from accessing privileged credentials.','Restrict CI runner network access; validate feasibility and document any unresolved limitations before G2.','Independently verify release eligibility outside unrestricted build authority.','Support independently authorized emergency deployment suspension.','Capture durable mandatory audit evidence for CI/CD identity and deployment activities.']
s=replace(s,row,row+'\n'+'\n'.join(f'| SSC-{i} | {t} |' for i,t in enumerate(controls,15)))
s=replace(s,'All 10 adversarial scenarios pass.','All 11 adversarial scenarios pass.')
row='| CYAC-15 | Continuous cybersecurity assurance handover complete. |'
s=replace(s,row,row+'\n| CYAC-16 | Zero unauthorized deployments in tested scenarios. |\n| CYAC-17 | Independent verification of CI/CD containment and recovery before authorized resumption. |')
s=replace(s,'All eight scenarios remain mandatory.','All eight operational scenarios remain mandatory; cybersecurity scenarios are additional.')
s=s.rstrip()+'\n| 1.3 | 2026-12-13 | Program Owner approved CYB-11, SSC-15–22, CYAC-02 update and CYAC-16–17; 19 scenarios and 57 formal executions. Individual traceability, delivery rebaseline and engineering validation pending; desktop/mobile visual review deferred. |\n'
v=replace(v,'10 cyber scenarios × 3 = 30','11 cyber scenarios × 3 = 33'); v=replace(v,'54 minimum formal executions','57 minimum formal executions')
labels=[('Pinned inputs and protected source','Scan code, secrets and images'),('Scoped short-lived build identity','Untrusted workflows denied'),('Build, inventory and sign artifact','Separate publish and release authority'),('Independent release verification','Digest, signature, provenance and SBOM'),('Protected deployment environment','Scoped deploy identity and runner access'),('Monitor and audit deployment','Independent emergency suspension')]
h=58+len(labels)*76
parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 {h}" role="img"><title>Secure software supply chain</title><desc>Conceptual release controls; runner restrictions subject to feasibility.</desc><rect width="360" height="{h}" fill="white"/><text x="180" y="28" text-anchor="middle" font-family="Arial,sans-serif" font-size="15" font-weight="bold" fill="#334155">Secure software supply chain</text>']
for i,(x,y) in enumerate(labels):
    top=46+i*76; color='#334155' if i<2 else '#315f9b' if i<5 else '#166534'
    parts.append(f'<rect x="16" y="{top}" width="328" height="56" rx="6" fill="{color}"/><text x="180" y="{top+22}" text-anchor="middle" font-family="Arial,sans-serif" font-size="13" fill="white">{escape(x)}</text><text x="180" y="{top+40}" text-anchor="middle" font-family="Arial,sans-serif" font-size="12" fill="white">{escape(y)}</text>')
    if i<len(labels)-1: parts.append(f'<path d="M180 {top+56} v16 m-5 -6 l5 6 5 -6" fill="none" stroke="#64748b" stroke-width="2"/>')
parts.append('</svg>'); sv=''.join(parts)
for data in (v,sv): ET.fromstring(data)
for path,data in ((md,s),(val,v),(supply,sv)):
    print(('UPDATE ' if a.apply else 'WOULD UPDATE ')+str(path))
    if a.apply:
        backup=path.with_name(path.name+'.v12.bak')
        if backup.exists(): raise SystemExit('Backup already exists: '+str(backup))
# Check all backups before writing any files.
if a.apply:
    for path,data in ((md,s),(val,v),(supply,sv)):
        path.with_name(path.name+'.v12.bak').write_bytes(path.read_bytes()); path.write_text(data,encoding='utf-8')
print('PASS: baseline anchors, SVG XML, 19 scenarios / 57 executions. Visual and engineering validation pending.')
