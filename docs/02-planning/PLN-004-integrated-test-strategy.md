# PLN-004 — Integrated Test Strategy

<!-- BASELINE-V2-PRECEDENCE -->
> **Baseline V2 — Active delivery baseline.** See [Baseline V2 — Release test plans](#baseline-v2--release-test-plans). The approved V2 amendment takes precedence over superseded V1 dates, financial estimates, single-release sequencing and standalone Warranty or G5/G6 provisions. Original mandatory requirements, technical controls and historical approval records remain retained. Integrated publication acceptance is pending.


**Version:** 1.2  
**Accountable assurance functions:** Quality Engineering / Information Security  
**Approval authority:** Program Owner  
**Status:** v1.2 Approved — December 13, 2026; G2 authorization pending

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

| Test type | Responsible function |
|---|---|
| TT-01 Functional; TT-02 Financial integrity; TT-03 Negative/boundary | Quality / Banking / Database |
| TT-04 Integration; TT-05 Resilience; TT-06 Recovery assurance | Quality / Resilience |
| TT-07 Performance; TT-09 Observability | Quality / Infrastructure / Observability |
| TT-08 Security | Information Security / Quality |
| TT-10 Deployment/configuration/schema | DevOps / Database / Quality |
| TT-11 Regression; TT-12 Usability | Quality / Business |
| TT-13 Operations; TT-14 Production readiness | SRE / Quality |

Mandatory traceability and critical journey regression coverage 100%; critical domain code coverage ≥90%; backend unit coverage ≥80%; all 19 mandatory scenarios passed; zero critical defects.

![Integrated delivery](assets/test-strategy/delivery.svg)

UAT/OAT may overlap remaining SIT only after relevant scope passes, stable versioned build, core journeys, environment/data readiness and no affecting blockers. OAT additionally requires recovery validation, working alerts and draft handbook. Material changes require impact assessment and regression. All acceptance completes before G3.

## 3. Environments and data

DEV, SIT, PRE-PROD and PROD are logically isolated and sequentially reuse the local host. Isolate databases, volumes, streams, consumer groups, caches, credentials, certificates, configurations and telemetry labels. Promote immutable images, migration scripts, reference data and manifests, never transaction balances or backlogs. Synthetic customer, account, payment, AML/Fraud, FX, lifecycle, performance and security datasets. Authorized opening postings, baseline capture, read-only independent reconciliation and evidence preservation precede non-production resets. No production reset. Infrastructure owns environments; DevOps releases; Database initialization; Simulation workloads; Quality readiness; Security access; SRE production acceptance.

## 4. Resilience and recovery

![Recovery timeline](assets/test-strategy/recovery.svg)

![Cybersecurity recovery timeline](assets/test-strategy/cyber-recovery.svg)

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

*External unavailability accounted separately under requirements; retain total disruption. Minimum three valid formal SIT executions per operational scenario (24), excluding engineering trials and retests; all applicable conditions pass on accepted release. One active fault, continuous workload, bounded duration, independent stop, restore before next. Measure detection T1−T0, initiation T2−T1, technical T3−T0, business T4−T0 and recovery gap T4−T3. Alert publication and visibility measured separately. Eventual recovery does not erase target breaches.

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

Exclude setup, warmup, cooldown, analysis and retests from machine total. P95/P99 milliseconds: balance/status 50/100; history 100/200; GMT 1000/2000; Wire durable bank acknowledgement 500/1000. Normal technical errors ≤0.1%; telemetry overhead P95 ≤5ms; Command Centre refresh ≤5s; payment traces 100%; zero loss/duplicates. Separate intentional throttling, business rejection and technical error. CPU normal/peak ≤70/85%; memory ≤80/90%; disk free ≥20GB; zero out-of-memory kills. Measure Docker aggregate CPU and memory against allocated resources; separately record physical host pressure and per-container/service utilization, limits, throttling and hotspots. Measure free disk on the backing filesystem. Record sampling windows and peak values. Observe pools, locks, replication lag, I/O, stream backlog, gateway rejection, telemetry drops and recovery concurrency.

![Performance workload](assets/test-strategy/workload.svg) Independent stress stop; tune or rebaseline if infeasible. Two-hour endurance is limited evidence.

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

**Cybersecurity resilience — approved scope.** Separate from eight operational scenarios:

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
| CYB11 | CI/CD and deployment identity compromise | Suspend deployments, revoke credentials, assess both regions and independently restore trusted deployment |

Isolated synthetic tests only. Validate supply chain inventory, pinned dependencies/actions, least privilege, image integrity and authorized deployment. Measure incident-to-detection, containment, technical and business restoration separately. Validate trusted destination, credential/image/configuration integrity and independent security clearance for cyber recovery. Dashboard posture Normal, Elevated, Critical, Contained, Unknown; stale telemetry must not appear healthy; contained requires validation before normal. Actual backend events, not UI-only simulation. No autonomous destructive actions or dedicated security platform assumed. Minimum three valid formal SIT executions per cybersecurity scenario (33); combined with 24 operational executions, total 57. Specialist assessments, feasibility tests and retests are additional. Direct critical detection ≤5s and alert visibility ≤1s after publication; stale posture ≤10s. Record onset (known or estimated), detection, verified containment, verified remediation, recovery authorization, restoration and final clearance. Independently validate technical, business, financial and security outcomes.

Validate scoped short-lived CI credentials, separate build/publish/release/deploy authorities, protected environments, untrusted workflow restrictions, runner network restrictions subject to feasibility, independent release eligibility, emergency suspension and durable CI audit. Require zero unauthorized deployments, postings or privileged actions, zero acknowledged mandatory audit loss, 100% mandatory audit evidence, release artifact verification and SBOM coverage, and zero unresolved critical vulnerabilities. Independent InfoSec clearance is mandatory. Continuous assurance ownership and evidence transfer at G6.

### Mandatory cybersecurity acceptance checks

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


## 9. Acceptance and stage gates

![Acceptance gates](assets/test-strategy/gates.svg)

| Gate | Mandatory testing evidence |
|---|---|
| G2 | Approved strategy, mandatory requirement mapping, plans, owners and acceptance criteria for all 20 engineering validation areas (EV-001–020), environment/data, effort/dependencies, cyber alignment |
| G3 | Applicable engineering feasibility evidence, mandatory SIT, integrity, 19 scenarios/57 valid executions, capacity, observability, security/cyber tests, UAT/OAT, coverage, defects, evidence, draft handbook |
| G4 | Release verification, critical regression, data initialization, deployment/rollback, migrations, security clearance, supply chain, handbook, knowledge transfer/reverse transfer, SRE takeover |
| G5 | Production journeys, reconciliation, authorized recovery checks, security verification, temporary simulation runtime/privileges removed, post-removal regression |
| G6 | Minimum 14 calendar days, stability/error budget, reconciliation, Warranty regression, accepted permissible risks, handbook, evidence archive and ongoing support and continuous cybersecurity assurance |

GO: mandatory conditions met. Conditional GO: mandatory conditions met with accepted permissible residuals. NO GO: mandatory failure, missing evidence, unsafe recovery or critical defect. Quality recommends integrated acceptance; Security independently clears security; Business and SRE retain acceptance; Owner authorizes. Gate summaries reference evidence in GOV-001, not a parallel gate structure.

## 10. Consolidation and approval

Following document review, align PLN-002 requirements, PLN-003 architecture, PLN-001 WBS/effort/cost and GOV-001 change/risk/dependency/traceability before G2. Reassess Initiation business case if materially affected. PLN-001 is authoritative for delivery effort and schedule; Warranty remains at least fourteen calendar days. Detailed WBS scheduling and costing remain G2 obligations. EV-016–020 cover independent alert/audit, containment, trusted pipeline, protected restoration and monitoring/recovery assurance respectively. Logical team separation on a shared resource does not constitute independent professional certification. No engineering execution authorized by this document.

**Approval:** Program Owner approved v1.2 on December 13, 2026. Individual requirements-to-test coverage mapping, ownership, planned execution windows and estimates remain G2 prerequisites. Detailed executable cases and engineering evidence are developed during Execution before the relevant tests and gates.

| Version | Change |
|---|---|
| 1.0 | Original strategy approved |
| 1.1 | Cybersecurity and program baseline alignment approved |
| 1.2 | Presentation, acceptance checks and planning/execution boundary clarified; approved |

### Engineering validation coverage

Planned checks only; no execution evidence claimed. WBS forecast windows define planned timing. Apply the approved PLN-004 thresholds and mandatory controls.

| EV | Accountable function | Delivery / validation WBS | Acceptance |
|---|---|---|---|
| EV-001 | Platform | WBS-005.01;WBS-005.02;WBS-005.03 | Measured CPU, memory and storage within PLN-004 limits; ARM64 startup passes |
| EV-002 | Database | WBS-013.02;WBS-013.03;WBS-013.04 | Zero acknowledged write loss; safe promotion |
| EV-003 | Messaging | WBS-009.03;WBS-009.04 | Zero acknowledged message loss and duplicate effects |
| EV-004 | Ledger / Quality | WBS-006.05;WBS-012.04;WBS-028.02 | Zero unexplained discrepancy, duplicate debit or unbalanced posting |
| EV-005 | Quality / Platform | WBS-031.01 | PLN-004 workload and latency/resource thresholds met |
| EV-006 | Recovery / Database | WBS-020.05;WBS-029.05;WBS-029.07 | Fencing and readiness verified; applicable RTO/RPO met |
| EV-007 | Observability | WBS-014.05;WBS-015.04 | Detection, visibility, trace coverage and freshness meet PLN-004 |
| EV-008 | Security | WBS-003.04;WBS-017.04;WBS-031.03 | Identity, authorization and encryption checks pass; no unauthorized access |
| EV-009 | Recovery / Security | WBS-022.04;WBS-021.04 | Authorized, audited, idempotent actions; unauthorized actions blocked |
| EV-010 | Quality / Recovery | WBS-027.04 | Allowlisted faults, emergency stop and verified reset |
| EV-011 | DevOps | WBS-025.05;WBS-033.03 | Compatible rollback and verified immutable release |
| EV-012 | DevOps / SRE | WBS-026.03;WBS-031.02;WBS-033.02 | Invalid configuration blocked; drift detected and controlled recovery verified |
| EV-013 | Database | WBS-006.01;WBS-033.02 | Compatible migration and pre/post reconciliation without acknowledged loss |
| EV-014 | SRE / Quality | WBS-034.04;WBS-035.01 | Temporary runtime removed; permanent controls and regression pass |
| EV-015 | Recovery / Quality | WBS-027.03;WBS-032.02 | Independent technical/business timing and RPO evidence against PLN-004 |
| EV-016 | Security / Observability | WBS-014.05;WBS-030.09 | Security detection and independent alert/audit meet approved timing and durability |
| EV-017 | Security / Platform | WBS-017.03;WBS-021.04;WBS-030.03;WBS-030.04 | Targeted revocation, isolation and connection termination independently verified |
| EV-018 | DevOps / Security | WBS-025.01;WBS-025.03;WBS-025.04;WBS-030.11 | Untrusted release blocked; independent verification and suspension demonstrated |
| EV-019 | Database / Security | WBS-024.05;WBS-030.10 | Trusted restoration and acknowledged transaction reconstruction reconcile |
| EV-020 | Security / Recovery | WBS-024.04;WBS-026.04;WBS-030.09 | Independent security monitoring and clearance; unknown readiness blocks recovery |

## Baseline V2 integrated acceptance implementation — 2026-12-28

The V2 test plan is release-gated and cumulative. R1, R2 and R3 each require applicable SIT, resilience, security, performance/capacity, UAT, OAT, financial reconciliation, traceability and regression evidence; later releases repeat prior applicable coverage rather than replacing it. G3 authorization is release-specific and G4 requires consolidated closure evidence.

The test catalogue retains mandatory controls, original requirements, production validation, simulation-tool cleanup and operational handover. Engineering/component test success is evidence input only; it does not constitute formal requirement acceptance. Formal acceptance is recorded only after independent evidence and the authorized release gate review.

## Baseline V2 — Release test plans

The consolidated test strategy remains authoritative.
The following release plans define cumulative scope.
No original mandatory test, security clearance,
financial control or acceptance threshold is waived.

Earlier standalone Warranty and G5/G6 provisions
are superseded by G3 per release, formal production
exit and consolidated G4 closure.

### R1 — GMT + Foundational Resilience test plan

**Baseline production target:** 2027-02-26

**Scenario coverage:** Four operational and six cybersecurity scenarios; GMT posting, reconciliation and recovery evidence.

| Assurance stage | Mandatory coverage |
|---|---|
| Component and contract | Applicable unit, API, schema, authorization and negative tests |
| Integrated SIT | End-to-end released journeys, downstream integrations, durable state and reconciliation |
| Performance | Applicable load, latency, saturation, recovery and resource limits |
| Resilience | Applicable scenarios, failure containment, recovery and cumulative regression |
| Security | Mandatory source, dependency, artifact, identity, authorization and applicable cyber validation |
| UAT | Customer journeys, payment outcomes, errors and business controls |
| OAT | Alerting, runbooks, monitoring, recovery, rollback and operational readiness |
| Financial assurance | Atomic posting, idempotency, unknown outcomes, settlement and reconciliation |
| Operational transition | Minimum 14 calendar days, documentation, KT and reverse-KT sign-off |
| G3 | Explicit Program Owner authorization after mandatory acceptance |
| Production validation | Authorized synthetic journeys, reconciliation, health, security and recovery smoke |
| Cleanup | Remove temporary testing runtime and permissions; retain evidence |
| Production exit | Post-cleanup regression and formal exit acceptance |

**Dependencies:** Foundation acceptance remains on HOLD. Applicable independent engineering may proceed only under existing conditional authorization.

A failed mandatory check blocks the applicable
authorization or exit. No automatic acceptance is
inferred from engineering completion or CI success.

[Release traceability](../00-program-governance/registers/traceability.csv)

### R2 — Wire + Distributed Resilience test plan

**Baseline production target:** 2027-03-31

**Scenario coverage:** Seven operational and nine cybersecurity scenarios; cross-product reconciliation and distributed recovery.

| Assurance stage | Mandatory coverage |
|---|---|
| Component and contract | Applicable unit, API, schema, authorization and negative tests |
| Integrated SIT | End-to-end released journeys, downstream integrations, durable state and reconciliation |
| Performance | Applicable load, latency, saturation, recovery and resource limits |
| Resilience | Applicable scenarios, failure containment, recovery and cumulative regression |
| Security | Mandatory source, dependency, artifact, identity, authorization and applicable cyber validation |
| UAT | Customer journeys, payment outcomes, errors and business controls |
| OAT | Alerting, runbooks, monitoring, recovery, rollback and operational readiness |
| Financial assurance | Atomic posting, idempotency, unknown outcomes, settlement and reconciliation |
| Operational transition | Minimum 14 calendar days, documentation, KT and reverse-KT sign-off |
| G3 | Explicit Program Owner authorization after mandatory acceptance |
| Production validation | Authorized synthetic journeys, reconciliation, health, security and recovery smoke |
| Cleanup | Remove temporary testing runtime and permissions; retain evidence |
| Production exit | Post-cleanup regression and formal exit acceptance |

**Dependencies:** Applicable R1 production exit and cumulative regression evidence remain mandatory.

A failed mandatory check blocks the applicable
authorization or exit. No automatic acceptance is
inferred from engineering completion or CI success.

[Release traceability](../00-program-governance/registers/traceability.csv)

### R3 — Enterprise + Cyber Resilience test plan

**Baseline production target:** 2027-04-29

**Scenario coverage:** All eight operational and eleven cybersecurity scenarios, with independent recovery assurance.

| Assurance stage | Mandatory coverage |
|---|---|
| Component and contract | Applicable unit, API, schema, authorization and negative tests |
| Integrated SIT | End-to-end released journeys, downstream integrations, durable state and reconciliation |
| Performance | Applicable load, latency, saturation, recovery and resource limits |
| Resilience | Applicable scenarios, failure containment, recovery and cumulative regression |
| Security | Mandatory source, dependency, artifact, identity, authorization and applicable cyber validation |
| UAT | Customer journeys, payment outcomes, errors and business controls |
| OAT | Alerting, runbooks, monitoring, recovery, rollback and operational readiness |
| Financial assurance | Atomic posting, idempotency, unknown outcomes, settlement and reconciliation |
| Operational transition | Minimum 14 calendar days, documentation, KT and reverse-KT sign-off |
| G3 | Explicit Program Owner authorization after mandatory acceptance |
| Production validation | Authorized synthetic journeys, reconciliation, health, security and recovery smoke |
| Cleanup | Remove temporary testing runtime and permissions; retain evidence |
| Production exit | Post-cleanup regression and formal exit acceptance |

**Dependencies:** Applicable R1 and R2 production exits, cumulative regression and mandatory security clearance.

A failed mandatory check blocks the applicable
authorization or exit. No automatic acceptance is
inferred from engineering completion or CI success.

[Release traceability](../00-program-governance/registers/traceability.csv)

### G4 — Consolidated closure acceptance

All three production exits, all 19 scenarios, at least
57 formal scenario executions, cumulative regression,
mandatory requirement coverage, independent technical,
business, financial and security recovery assurance,
operational ownership and accepted evidence archive
are required before explicit program closure approval.
