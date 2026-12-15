from pathlib import Path
from defusedxml import ElementTree as ET
from html import escape
root=Path('docs/02-planning'); assets=root/'assets/test-strategy'; assets.mkdir(parents=True,exist_ok=True)
def diagram(name,title,items):
 w=720; h=76+len(items)*68
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}"><rect width="{w}" height="{h}" rx="12" fill="#f1f5f9"/><g font-family="Arial,sans-serif"><text x="360" y="32" text-anchor="middle" font-size="20" font-weight="bold" fill="#334155">{escape(title)}</text>']
 for i,(a,b) in enumerate(items):
  y=48+i*68;s.append(f'<rect x="35" y="{y}" width="650" height="56" rx="7" fill="{"#166534" if i==len(items)-1 else "#334155"}"/><text x="360" y="{y+22}" text-anchor="middle" font-size="16" font-weight="bold" fill="white">{escape(a)}</text><text x="360" y="{y+42}" text-anchor="middle" font-size="13" fill="white">{escape(b)}</text>')
  if i<len(items)-1:s.append(f'<path d="M360 {y+56} v10 l-4 -4 m4 4 l4 -4" stroke="#64748b" fill="none"/>')
 s.append('</g></svg>'); data=''.join(s);ET.fromstring(data);(assets/f'{name}.svg').write_text(data)
diagram('delivery','Integrated validation',[('Design and development','Contracts, unit and component tests'),('Integration','Smoke, functional and financial validation'),('SIT readiness','Relevant scope passed; stable build; no blockers'),('UAT and OAT','Controlled overlap after respective readiness checks'),('Closure','Independent evidence and gate recommendation')])
diagram('recovery','Recovery evidence',[('T0 — Fault','Controlled workload and baseline'),('T1 — Detection','Alert publication and visibility recorded separately'),('T2 — Recovery initiation','Authorized action and safety checks'),('T3 — Technical restoration','Independent service readiness'),('T4 — Business restoration','Reconcile affected payments and verify integrity')])
diagram('security','Cyber assurance',[('Engineering','Static, dynamic, dependency and infrastructure assessments'),('Information Security','Specialist assessment and penetration testing'),('Containment','Authorized isolation and credential remediation'),('Recovery assurance','Verify destination trust and financial integrity'),('Clearance','Security endorsement and integrated gate evidence')])
diagram('gates','Acceptance gates',[('G2 — Planning','Coverage, ownership, schedule and alignment'),('G3 — Execution','Integrated validation and acceptance'),('G4 — Pre-Production','Rehearsal, security clearance and takeover'),('G5 — Production','Validation and simulation runtime removal'),('G6 — Warranty','14 calendar days minimum; ongoing support')])
text='''# PLN-004 — Integrated Test Strategy

**Version:** 0.1 — Consolidated review draft  
**Accountable assurance functions:** Quality Engineering / Information Security  
**Approval authority:** Program Owner  
**Status:** Strategy decisions approved; document approval and G2 alignment pending.

## 1. Objectives and principles

Validate continuity, financial integrity, detection, recovery, capacity, security and operational readiness. Requirements-driven, shift-left, automation-first testing uses actual committed transactions, independent validation, controlled faults, separate technical/business outcomes and reproducible evidence. No waiver of mandatory controls. Synthetic data and logical regions do not establish real network, physical disaster recovery or regulatory certification.

## 2. Test levels, types and coverage

| Level | Accountable function |
|---|---|
| Unit / component integration | Component Engineering |
| Contract / system integration (SIT) | Quality Engineering |
| Specialist security | Information Security |
| User acceptance (UAT) | Business |
| Operational acceptance (OAT) | SRE / Production Support |
| Production validation | Quality Engineering, with Security and SRE endorsements |

Test types TT-01–14: functional, financial integrity, negative/boundary, integration, resilience, recovery assurance, performance, security, observability, deployment/configuration/schema, regression, usability, operations and production readiness. Mandatory traceability and critical journey regression coverage 100%; critical domain code coverage ≥90%; backend unit coverage ≥80%; eight operational scenarios passed; zero critical defects.

![Integrated delivery](assets/test-strategy/delivery.svg)

UAT/OAT may overlap remaining SIT only after relevant scope passes, stable versioned build, core journeys, environment/data readiness and no affecting blockers. OAT additionally requires recovery validation, working alerts and draft handbook. Material changes require impact assessment and regression. All acceptance completes before G3.

## 3. Environments and data

DEV, SIT, PRE-PROD and PROD are logically isolated and sequentially reuse the local host. Isolate databases, volumes, streams, consumer groups, caches, credentials, certificates, configurations and telemetry labels. Promote immutable images, migration scripts, reference data and manifests, never transaction balances or backlogs. Synthetic customer, account, payment, AML/Fraud, FX, lifecycle, performance and security datasets. Authorized opening postings, baseline capture, read-only independent reconciliation and evidence preservation precede non-production resets. No production reset. Infrastructure owns environments; DevOps releases; Database initialization; Simulation workloads; Quality readiness; Security access; SRE production acceptance.

## 4. Resilience and recovery

![Recovery timeline](assets/test-strategy/recovery.svg)

| Scenario | Technical / business target (seconds) |
|---|---:|
| RS01 Dependency unavailable | 30 / 120* |
| RS02 Dependency latency | 30 / 120* |
| RS03 Surge | 15 / 60 |
| RS04 App instance failure | 10 / 30 |
| RS05 Primary database failure | 30 / 120 |
| RS06 Consumer failure | 30 / 300 |
| RS07 Region failure | 60 / 300 |
| RS08 External unknown outcome | 30 / 300* |

*External unavailability accounted separately under requirements; retain total disruption. Minimum three valid formal SIT executions per scenario (24), excluding engineering trials and retests; all applicable conditions pass on accepted release. One active fault, continuous workload, bounded duration, independent stop, restore before next. Measure detection T1−T0, initiation T2−T1, technical T3−T0, business T4−T0 and recovery gap T4−T3. Alert publication and visibility measured separately. Eventual recovery does not erase target breaches.

Validate zero lost acknowledged payments, duplicate postings, imbalance, unauthorized actions or unexplained discrepancies. Check before reservation, after reservation, after debit before submission, unknown external outcome, confirmed failure, external success with incomplete accounting and completed replay. Release reservation only when safe; compensate only confirmed unsuccessful outcome; unknown retains commitment; recover accounting without resubmission. Validate readiness rejection, fencing, manual/automatic authorization, conflicting actions, fallback and manual failback. Independent assurance must not accept recovery status without evidence.

## 5. Performance and capacity

Workload mix: balance 40%, history 25%, GMT 20%, Wire 15%; login, refresh and polling measured separately.

| Test | TPS | Minutes |
|---|---:|---:|
| Normal | 100 | 15 |
| Peak | 250 | 15 |
| Surge | 500 | 10 |
| Spike | 100→500 | 10 |
| Stress | Bounded maximum | 20 |
| Endurance | 100 | 120 |
| Payment-heavy | 250 | 15 |
| Total machine execution | | 205 |

Exclude setup, warmup, cooldown, analysis and retests from machine total. P95/P99 milliseconds: balance/status 50/100; history 100/200; GMT 1000/2000; Wire durable bank acknowledgement 500/1000. Normal technical errors ≤0.1%; telemetry overhead P95 ≤5ms; Command Centre refresh ≤5s; payment traces 100%; zero loss/duplicates. Separate intentional throttling, business rejection and technical error. CPU normal/peak ≤70/85%; memory ≤80/90%; disk free ≥20GB; zero out-of-memory kills. Observe pools, locks, replication lag, I/O, stream backlog, gateway rejection, telemetry drops and recovery concurrency. Independent stress stop; tune or rebaseline if infeasible. Two-hour endurance is limited evidence.

## 6. Execution, automation and accountability

Pytest, Playwright, k6, Toxiproxy, Docker, GitHub Actions, Grafana and read-only SQL support testing. Commit: static/unit; pull request: coverage/contracts/security; deployment: smoke/integration; increment: regression; material change: impacted suites; formal SIT: full suite; pre-production: critical regression/rehearsal; production: authorized validation; Warranty: impact-based regression. Mandatory failures block progression.

Quality owns integrated functional, financial, performance, resilience, observability and functional security validation. Security owns specialist assessments and clearance. Engineering owns unit/component tests and remediation; Simulation executes faults; Resilience executes recovery; Business accepts UAT; SRE accepts OAT; TPM coordinates; Owner authorizes gates. Runtime Recovery Assurance is itself under test.

Maintain tests/ by unit, contract, integration, functional, financial-integrity, resilience, performance, security, regression, acceptance and fixtures. Catalogue and summarized evidence under docs/03-execution/testing/. Retain reusable tests outside production runtime; archive formal cycles, UAT/OAT records and experiment/performance assets; remove temporary outputs after evidence preservation. G3 cleanup, G4 packaging exclusion, G5 runtime/privilege removal and post-removal regression, G6 archive/handover. Track human effort separately from machine and dependency time.

## 7. Defects, evidence and traceability

GitHub Issues for engineering defects; sensitive security findings in restricted records. Escalate material gate/schedule impacts to GOV-001. Severity S1 critical (immediate), S2 high (same working day), S3 medium (two working days), S4 low (next review); priority separate. Identify, triage, assign, fix, retest/regress, independently close or reopen. No mandatory failure accepted. Security validates specialist findings; Quality validates integrated regression.

Statuses: Not Run, In Progress, Passed, Failed, Blocked, Invalid, Not Applicable (justified). Completion=(passed+failed)/applicable planned; pass rate=passed/(passed+failed); coverage=mapped/applicable requirements; validation=fully satisfied/applicable requirements; defect closure=closed/identified. Latest applicable result per case; retain history and required repeat evidence. Blocked/invalid not passed.

Trace business objective → requirement → architecture → WBS → test → execution evidence → validation → gate; bidirectional, many-to-many. Record case/execution IDs, requirement, release/commit, environment/config, data, timestamps, expected/actual, status, evidence, defects and executing/validating teams. Resilience includes recovery timestamps, affected transactions, reconciliation and audit. Archive by release/cycle; raw outputs separately; telemetry per policy; preserve durable financial/security/recovery evidence and gate approvals.

## 8. Security testing and assurance

Information Security accountable; Quality owns functional security regression. Engineering remediation remains with affected teams.

| Assessment | Responsible | Proposed tools |
|---|---|---|
| Static analysis (SAST) | Application | Bandit, Semgrep |
| Dynamic analysis (DAST) | Platform/DevOps | OWASP ZAP |
| Composition analysis (SCA) | Application/DevOps | Trivy |
| Images, secrets, supply chain | DevOps | Trivy, Gitleaks, Syft, Cosign |
| Network/infrastructure | Infrastructure | Nmap, Checkov |
| Database | Database Platform | Access/control checks |
| Identity/certificates | Security/Identity | Control checks |
| Penetration testing | Security specialists | ZAP and manual assessment |

Tools subject to licensing, compatibility and resource validation. Cover authentication/session lifecycle, authorization, service identity/mTLS, segmentation, database/messaging isolation, secret rotation/revocation, injection, payment screening bypass, privileged recovery, audit and release provenance. Start scans during development/build; dynamic assessment on stable deployments; specialist assessment after relevant controls operational; remediation and retest scheduled; clearance before G4. No unresolved critical vulnerabilities or mandatory control failures; no unauthorized financial/recovery operations; evidence preserved; permissible findings formally accepted by Security. Verify temporary privilege removal before G5.

![Cyber assurance](assets/test-strategy/security.svg)

**Cyber enhancement — strategy approved; requirements/design/effort alignment pending before G2.** Separate from eight operational scenarios:

| ID | Threat | Expected control outcome |
|---|---|---|
| CYB01 | Credential abuse | Throttle, protect, alert |
| CYB02 | Compromised session | Restrict, revoke, contain |
| CYB03 | Compromised service | Prevent lateral movement |
| CYB04 | Compromised credentials | Revoke and rotate |
| CYB05 | Untrusted dependency/image | Block unauthorized release |
| CYB06 | Unauthorized configuration | Reject or detect drift |
| CYB07 | Payment API abuse | Prevent unauthorized payments |
| CYB08 | Privileged recovery abuse | Deny and audit |
| CYB09 | Security monitoring disruption | Unknown posture; restrict unsafe recovery |
| CYB10 | Destructive data incident | Contain and recover with integrity |

Isolated synthetic tests only. Validate supply chain inventory, pinned dependencies/actions, least privilege, image integrity and authorized deployment. Measure incident-to-detection, containment, technical and business restoration separately. Validate trusted destination, credential/image/configuration integrity and independent security clearance for cyber recovery. Dashboard posture Normal, Elevated, Critical, Contained, Unknown; stale telemetry must not appear healthy; contained requires validation before normal. Actual backend events, not UI-only simulation. No autonomous destructive actions or dedicated security platform assumed. Thresholds, repeat counts, storage and architecture pending alignment.

## 9. Acceptance and stage gates

![Acceptance gates](assets/test-strategy/gates.svg)

| Gate | Mandatory testing evidence |
|---|---|
| G2 | Approved strategy, mandatory requirement mapping, all 15 engineering validation areas, environment/data, effort/dependencies, cyber alignment |
| G3 | Mandatory SIT, integrity, eight scenarios/24 valid executions, capacity, observability, security/cyber tests, UAT/OAT, coverage, defects, evidence, draft handbook |
| G4 | Release verification, critical regression, data initialization, deployment/rollback, migrations, security clearance, supply chain, handbook, knowledge transfer/reverse transfer, SRE takeover |
| G5 | Production journeys, reconciliation, authorized recovery checks, security verification, temporary simulation runtime/privileges removed, post-removal regression |
| G6 | Minimum 14 calendar days, stability/error budget, reconciliation, Warranty regression, accepted permissible risks, handbook, evidence archive and ongoing support |

GO: mandatory conditions met. Conditional GO: mandatory conditions met with accepted permissible residuals. NO GO: mandatory failure, missing evidence, unsafe recovery or critical defect. Quality recommends integrated acceptance; Security independently clears security; Business and SRE retain acceptance; Owner authorizes. Gate summaries reference evidence in GOV-001, not a parallel gate structure.

## 10. Consolidation and approval

Following document review, align PLN-002 requirements, PLN-003 architecture, PLN-001 WBS/effort/cost and GOV-001 change/risk/dependency/traceability before G2. Reassess Initiation business case if materially affected. Existing 220-hour estimate not reconciled with expanded test scope. Logical team separation on a shared resource does not constitute independent professional certification. No engineering execution authorized by this document.

**Approval:** Pending Program Owner document review. Cross-artifact alignment remains a separate G2 prerequisite.
'''
p=root/'PLN-004-integrated-test-strategy.md';p.write_text(text);print(f'Created {p}; {len(text.split())} words; 4 SVGs validated')
