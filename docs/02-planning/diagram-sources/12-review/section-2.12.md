### 2.12 Architecture Review, Decision Register & Requirements Traceability

#### 2.12.1 Architecture decision register

The following register consolidates the approved
architecture decisions established during Planning.

Architecture decision approval establishes the
intended design. It does not establish implementation
completion, demonstrated feasibility or production readiness.

| Decision ID | Architecture decision | Reference | Status |
|---|---|---|---|
| ADR-001 | Four-plane architecture with removable testing runtime | 2.1 | Approved |
| ADR-002 | Separation of application, domain and infrastructure layers | 2.1–2.2 | Approved |
| ADR-003 | Eleven independently deployable banking service boundaries | 2.2 | Approved |
| ADR-004 | Shared authoritative Account and Ledger Service | 2.2–2.4 | Approved |
| ADR-005 | Mandatory compliance and baseline fraud screening | 2.2 | Approved |
| ADR-006 | Conditional enhanced screening and cross-product risk assessment | 2.2 | Approved |
| ADR-007 | Shared FX and pricing capability with protected quote validity | 2.2 | Approved |
| ADR-008 | Shared reconciliation capability with product-specific processing | 2.2 | Approved |
| ADR-009 | Hybrid synchronous and asynchronous GMT processing | 2.3 | Approved |
| ADR-010 | Asynchronous Wire submission and settlement | 2.3 | Approved |
| ADR-011 | Independent Bank ACK, Network ACK and settlement confirmation | 2.3 | Approved |
| ADR-012 | Financial commitment before external payment submission | 2.3–2.4 | Approved |
| ADR-013 | Compensating financial entries for confirmed unsuccessful payments | 2.3–2.4 | Approved |
| ADR-014 | Verification before retrying uncertain external outcomes | 2.3 | Approved |
| ADR-015 | Single retry ownership for each operation | 2.3 | Approved |
| ADR-016 | Service-owned authoritative databases | 2.4 | Approved |
| ADR-017 | Separate product clearing accounts within the shared ledger | 2.4 | Approved |
| ADR-018 | Atomic funds reservation and concurrent balance protection | 2.4 | Approved |
| ADR-019 | Transactional outbox and idempotent message consumption | 2.4 | Approved |
| ADR-020 | Persistent end-to-end idempotency controls | 2.4 | Approved |
| ADR-021 | Criticality-based database replication | 2.4 | Approved |
| ADR-022 | Active-passive simulated regional architecture | 2.5 | Approved |
| ADR-023 | Segmented customer, application, data and management networks | 2.5 | Approved |
| ADR-024 | Independent horizontal application and consumer scaling | 2.5 | Approved |
| ADR-025 | Readiness-gated automatic and authorized manual failover | 2.5 | Approved |
| ADR-026 | Controlled manual regional failback | 2.5 | Approved |
| ADR-027 | Distributed resilience controls with centralized coordination | 2.6 | Approved |
| ADR-028 | Eight mandatory resilience scenarios | 2.6 | Approved |
| ADR-029 | Independent technical and business recovery validation | 2.6 | Approved |
| ADR-030 | OpenTelemetry-based observability architecture | 2.7 | Approved |
| ADR-031 | Persistent transaction correlation across multiple traces | 2.7 | Approved |
| ADR-032 | Event-driven critical alerts and metrics-based detection | 2.7 | Approved |
| ADR-033 | Persistent SLO and error-budget measurement | 2.7 | Approved |
| ADR-034 | Banking independence from telemetry availability | 2.7 | Approved |
| ADR-035 | Six-module Enterprise Resilience Command Centre | 2.8 | Approved |
| ADR-036 | Actual authenticated k6 workload generation | 2.8 | Approved |
| ADR-037 | Restricted and controlled failure injection | 2.8 | Approved |
| ADR-038 | Permanent Operational Control Service | 2.8 | Approved |
| ADR-039 | Removal of temporary testing runtime before Warranty | 2.8 | Approved |
| ADR-040 | Separate customer and workforce identity domains | 2.9 | Approved |
| ADR-041 | Local JWT validation and trusted JWKS distribution | 2.9 | Approved |
| ADR-042 | TLS, mutual TLS and scoped service authorization | 2.9 | Approved |
| ADR-043 | Simplified protected local secret management | 2.9 | Approved |
| ADR-044 | Durable security and operational audit | 2.9 | Approved |
| ADR-045 | GitHub-based CI/CD and immutable release artifacts | 2.10 | Approved |
| ADR-046 | Controlled rolling deployment and compatible rollback | 2.10 | Approved |
| ADR-047 | Versioned configuration and drift detection | 2.10 | Approved |
| ADR-048 | Service-owned expand-migrate-contract schema evolution | 2.10 | Approved |
| ADR-049 | Lightweight approved technology stack | 2.11 | Approved |
| ADR-050 | Provisional optimized resource allocation | 2.11 | Approved |
| ADR-051 | Incremental capacity benchmarking and remediation | 2.11 | Approved |

The decision identifiers are consolidated documentation
references assigned for architecture traceability.

Implementation mechanisms, configuration values and
measured outcomes remain subject to the applicable
validation activities.

Material deviations require documented assessment
and Program Owner approval.

#### 2.12.2 Requirements traceability

##### Business outcome alignment

| Business outcome | Architecture response | Reference |
|---|---|---|
| BO-01 Business continuity | Traffic management, failure containment and regional recovery | 2.5–2.6 |
| BO-02 Proactive detection and impact reduction | Telemetry, alerting and automated containment | 2.6–2.8 |
| BO-03 Financial integrity and reconciliation | Ledger, idempotency, durable messaging and reconciliation | 2.2–2.4 |
| BO-04 Correlated observability | Metrics, logs, traces and persistent transaction correlation | 2.7–2.8 |
| BO-05 Recovery assurance | Independent technical and business validation | 2.6–2.8 |
| BO-06 Evidence-based validation | Controlled experiments, testing and retained evidence | 2.8–2.11 |

##### Functional requirements alignment

| Requirement family | Architecture coverage | Reference |
|---|---|---|
| FR-C01–08 | Customer banking journeys, authentication and payment status | 2.2–2.4, 2.9 |
| FR-R01–07 | Compliance, fraud and cross-product risk controls | 2.2–2.4 |
| FR-CC01–09 | Shared Command Centre controls and operational alerts | 2.7–2.8 |
| FR-E01–16 | Executive business visibility and recovery exposure | 2.6–2.8 |
| FR-T01–10 | Logical and runtime service topology | 2.5, 2.7–2.8 |
| FR-O01–14 | Metrics, logs, traces and correlated investigation | 2.7–2.8 |
| FR-TM01–14 | Actual workload generation and traffic management | 2.5, 2.8, 2.11 |
| FR-RE01–16 | Controlled resilience experiments and evidence | 2.6, 2.8 |
| FR-RA01–18 | Recovery, reconciliation and operational assurance | 2.4, 2.6–2.9 |

##### Non-functional requirements alignment

| Requirement family | Architecture coverage | Reference |
|---|---|---|
| Performance | Capacity, admission, workload and latency validation | 2.3, 2.5, 2.7, 2.11 |
| NFR-AV01–25 | Availability, SLOs, error budgets and change classification | 2.5–2.7, 2.10 |
| NFR-RC01–10 | Technical and business RTO, protected-data RPO | 2.4–2.6 |
| NFR-DI01–12 | Financial integrity and transaction consistency | 2.2–2.4, 2.6 |
| NFR-SC01–10 | Horizontal scaling and controlled capacity management | 2.5, 2.8, 2.11 |
| NFR-SE01–18 | Authentication, authorization, network and data protection | 2.5, 2.9 |
| NFR-OB01–21 | Correlated telemetry, alerting and visibility resilience | 2.7–2.8 |
| NFR-MA01–15 | Maintainability, versioning, deployment and rollback | 2.1, 2.10–2.11 |

##### Business integrity alignment

| Integrity control | Architecture response | Reference |
|---|---|---|
| BI-01 | Persistent idempotency and unique financial operation identity | 2.3–2.4 |
| BI-02 | Atomic funds reservation and available-balance validation | 2.4 |
| BI-03 | Mandatory screening and applicable enhanced risk assessment | 2.2–2.3 |
| BI-04 | Completion only after required settlement and accounting evidence | 2.3 |
| BI-05 | Explicit uncertain-outcome verification | 2.3–2.4 |
| BI-06 | Release or compensate confirmed unsuccessful operations | 2.3–2.4 |
| BI-07 | Recovery consistency and reconciliation | 2.4, 2.6 |
| BI-08 | Durable and protected audit evidence | 2.4, 2.9 |

BI-06 and associated financial lifecycle requirements
require alignment through Planning Action PA-001.

The above tables establish requirement-family
architecture coverage.

They do not represent completed individual
requirement-to-test traceability.

Individual requirement identifiers, architecture
references, test cases and acceptance evidence
must be reconciled against the authoritative
PLN-002 requirements baseline.

The Integrated Test Strategy, PLN-004, establishes
the detailed requirement-to-test traceability matrix.

##### Resilience scenario traceability

| Scenario | Architecture controls | Validation focus |
|---|---|---|
| RS-01 Downstream unavailable | Circuit breaker, bounded retry and durable pending state | Dependency isolation and recovery |
| RS-02 Latency and timeout | Timeout budgets, backoff, jitter and retry ownership | Latency containment and retry amplification |
| RS-03 Traffic surge | Rate limiting, backpressure, load shedding and scaling | Capacity protection |
| RS-04 Application crash | Health checks, routing isolation and restart | Instance recovery |
| RS-05 Database failure | Write safety, replication, fencing and promotion | Durability and financial consistency |
| RS-06 Messaging backlog | Consumer scaling, bounded queues and backpressure | Durable processing and backlog recovery |
| RS-07 Regional outage | Readiness-gated regional failover | Regional continuity and safe promotion |
| RS-08 Partial transaction | Idempotency, outcome verification and reconciliation | Financial integrity and recovery |

All eight scenarios remain mandatory.

Each scenario requires baseline, disruption,
containment, recovery and assurance evidence.

#### 2.12.3 Architecture risks, assumptions and dependencies

##### Architecture risk register

| Risk ID | Risk | Rating | Mitigation | Status |
|---|---|---|---|---|
| AR-001 | Shared-host memory capacity may be insufficient | High | Incremental resource benchmarking and tuning | Open |
| AR-002 | Zero-RPO durability may not be achievable with the provisional replication design | High | Validate persistence, acknowledgement and failover policies | Open |
| AR-003 | Architecture complexity may exceed available delivery effort | High | Dependency-driven delivery sequencing and early integration | Open |
| AR-004 | Full payment tracing may exceed stress-workload capacity | Medium-High | Measure instrumentation, ingestion and storage overhead | Open |
| AR-005 | ARM64 compatibility may constrain selected images | Medium | Validate pinned images before integration | Open |
| AR-006 | Database failover may exceed approved recovery targets | TBD | Validate fencing, promotion and readiness | Open |
| AR-007 | Durable messaging may lose acknowledged work during failure | TBD | Validate persistence and recovery guarantees | Open |
| AR-008 | Restricted fault injection may require additional runtime permissions | TBD | Implement allowlisted adapters and independent safety controls | Open |
| AR-009 | Telemetry failure may obscure recovery evidence | TBD | Independent watchdog and stale-state controls | Open |
| AR-010 | Rolling deployment may exceed available temporary capacity | TBD | Validate replacement and drain capacity | Open |
| AR-011 | Certificate and secret rotation may interrupt service connectivity | TBD | Controlled rotation and readiness validation | Open |
| AR-012 | Schema migration may compromise financial consistency | TBD | Compatible migrations and reconciliation | Open |
| AR-013 | Operational and audit persistence may exceed provisional resource allocation | TBD | Establish storage ownership, durability and sizing | Open |
| AR-014 | External outcome uncertainty may prolong business recovery | TBD | Outcome inquiry, reconciliation and controlled intervention | Open |

The first five ratings reflect the approved
architecture feasibility assessment.

Additional risks consolidate outstanding design
and validation concerns. Their formal ratings,
ownership and treatment dates require integrated
program planning.

##### Architecture assumptions

| ID | Assumption |
|---|---|
| AA-001 | The local Apple Silicon host remains available for implementation |
| AA-002 | Docker resources can be configured within the approved host envelope |
| AA-003 | Required container images support ARM64 or an acceptable compatible runtime |
| AA-004 | All customer, payment and external network data are synthetic |
| AA-005 | Logical regional simulation is sufficient for the approved learning objectives |
| AA-006 | External payment networks are controlled persistent simulators |
| AA-007 | Logical environments may operate sequentially |
| AA-008 | Applicable free-use software editions remain available |
| AA-009 | Approved business and security controls remain mandatory during optimization |
| AA-010 | Operational decisions use deterministic policies and authorized human actions |

##### Architecture dependencies

| Dependency | Required capability |
|---|---|
| Identity | Trusted authentication and scoped service identity |
| Financial persistence | Atomic posting, reservation and authoritative transaction evidence |
| Durable messaging | Safe acknowledgement, delivery and recovery |
| External network simulation | Persistent instruction identity and outcome verification |
| Regional infrastructure | Routing, replication, fencing and readiness |
| Observability | Correlated telemetry and reliable freshness assessment |
| Operational Control | Authorized and durable recovery coordination |
| Testing infrastructure | Controlled workload and failure injection |
| Engineering delivery | Versioned artifacts, configuration and migration compatibility |
| Host capacity | Sufficient measured CPU, memory and storage |

##### Architectural limitations

- The two simulated regions share one physical host.
- Physical-host disaster recovery is not demonstrated.
- External payment networks are simulated.
- Enterprise regulatory compliance is not certified.
- Physical enterprise firewalls and carrier-grade DDoS protection are not reproduced.
- Annual availability objectives cannot be proven through a short simulation.
- Provisional resource estimates are not measured capacity.
- Architecture approval does not establish production readiness.

#### 2.12.4 Outstanding architecture actions and validation

##### Planning actions

| Action ID | Required action | Proposed owner | Required checkpoint |
|---|---|---|---|
| PA-001 | Align PLN-002 with approved financial lifecycle and related architecture refinements | Program Owner | Before G2 |
| PA-002 | Complete consolidated PLN-003 technical and visual review | Program Owner | Before PLN-003 publication |
| PA-003 | Reconcile architecture coverage against individual PLN-002 requirements | Program Owner | Before G2 |
| PA-004 | Resolve GOV-001 governance exception EXC-001 | Program Owner | Before G2 |
| PA-005 | Incorporate architecture dependencies and feasibility risks into PLN-001 | Program Owner | Before G2 |
| PA-006 | Incorporate architecture validation into PLN-004 | Program Owner | Before G2 |

PA-001 is the previously established requirements
alignment action.

PA-002 through PA-006 are consolidated planning
action references proposed for tracking and
require confirmation in the integrated plan.

##### PA-001 requirements alignment scope

The requirements baseline must be reconciled with
the approved architecture for:

- Financial reservation and debit sequence.
- Financial commitment before external submission.
- Product-specific clearing and settlement.
- Independent Bank ACK and Network ACK.
- Customer-visible pending payment states.
- Confirmed unsuccessful payment compensation.
- Unknown external outcome verification.
- Accounting recovery without duplicate submission.
- Reconciliation and financial-integrity acceptance.
- Regional readiness and failover refinements.
- Removal of temporary testing infrastructure before Warranty.

Requirements changes must preserve traceability
and receive explicit approval.

PLN-002 is not modified by this architecture
documentation script.

##### Outstanding engineering validation

| Reference | Validation area | Required evidence |
|---|---|---|
| EV-001 | Resource feasibility | Measured incremental runtime consumption |
| EV-002 | Database durability | Acknowledged-write recovery and safe promotion |
| EV-003 | Messaging durability | Acknowledged-message recovery and deduplication |
| EV-004 | Financial integrity | Transaction conservation and reconciliation |
| EV-005 | Performance | Approved sustained, peak and stress workloads |
| EV-006 | Regional resilience | Readiness, fencing, failover and failback |
| EV-007 | Observability | Coverage, latency, freshness and failure isolation |
| EV-008 | Security | Identity, authorization, encryption and audit |
| EV-009 | Operational controls | Authorized, idempotent and durable actions |
| EV-010 | Experiment safety | Allowlisted injection and verified termination |
| EV-011 | Deployment | Rolling replacement and compatible rollback |
| EV-012 | Configuration | Version validation, drift and controlled recovery |
| EV-013 | Schema evolution | Concurrent-write-safe compatible migration |
| EV-014 | Warranty transition | Testing runtime removal and permanent capability validation |
| EV-015 | Recovery assurance | Independent technical and business RTO/RPO evidence |

These validation groups consolidate the detailed
validation registers contained in Sections 2.1–2.11.

The detailed section-level validation references
remain applicable.

PLN-004 must establish individual test cases,
expected results, measurement boundaries and
acceptance criteria.

##### Outstanding implementation design details

| Area | Detail requiring resolution |
|---|---|
| Screening | Thresholds, velocity windows and risk freshness |
| FX | Quote expiry, refresh policy and fee treatment |
| Settlement | Synthetic calendars, cutoffs and processing windows |
| Financial accounting | Fee recognition, refund and FX posting details |
| Database replication | Exact durability, fencing and promotion mechanisms |
| Messaging | Persistence, acknowledgement, replication and recovery |
| Operational persistence | Storage ownership, capacity and protected-data RPO |
| SLO persistence | Storage ownership and measurement policy |
| Retry policies | Operation-specific budgets, deadlines and backoff |
| Scaling | Minimum, maximum, cooldown and capacity thresholds |
| Security | Key rotation, revocation and certificate lifecycle |
| Telemetry | Scrape intervals, alert rules and independent watchdog |
| Configuration | Hot reload versus controlled restart |
| Deployment | Batch sizing, drain timing and rollback boundaries |
| Capacity | Measured component resource allocations |
| Technology | Pinned versions, image digests and license verification |

These details must be resolved at the applicable
planning or implementation checkpoint.

Any unresolved item affecting the validity of
the G2 baseline must be explicitly assessed
before engineering execution is authorized.

#### 2.12.5 Architecture approval and publication

##### Architecture review checklist

| Review area | Current status |
|---|---|
| Architecture decisions 2.1–2.11 | Approved |
| Architecture document generation | Awaiting structural verification |
| Requirements-family coverage | Drafted |
| Individual requirements reconciliation | Pending |
| Technical consistency review | Pending |
| Diagram structural validation | Pending consolidated verification |
| Desktop diagram readability | Pending |
| Mobile diagram readability | Pending |
| Light and dark theme readability | Pending |
| Diagram-to-text consistency | Pending |
| Architecture risk consolidation | Drafted |
| Outstanding action confirmation | Pending |
| Final Program Owner document approval | Pending |
| GitHub publication | On hold |

##### Document approval conditions

Before PLN-003 publication:

1. Verify all architecture sections are present.
2. Verify all referenced SVG assets exist.
3. Verify diagram source and rendered asset consistency.
4. Review diagrams for readability, clipping and overlap.
5. Review technical consistency across architecture sections.
6. Reconcile the document against approved architecture decisions.
7. Confirm outstanding risks and validation activities.
8. Obtain explicit Program Owner publication approval.

##### Planning gate relationship

PLN-003 is one of four mandatory Planning artifacts.

| Artifact | Purpose |
|---|---|
| PLN-001 Integrated Program Plan | Delivery baseline, workstreams, schedule, financials and governance |
| PLN-002 Requirements Specification | Authoritative business, functional and non-functional requirements |
| PLN-003 Architecture & Design | Approved technical design and architecture decisions |
| PLN-004 Integrated Test Strategy | Verification, validation and acceptance approach |

Publication of PLN-003 does not independently
authorize engineering execution.

Engineering execution remains subject to
G2 Planning Baseline Review authorization.

##### Approval record

| Approval field | Status |
|---|---|
| Document | PLN-003 Architecture & Design |
| Architecture decisions | Sections 2.1–2.11 approved |
| Document status | Draft pending consolidated review |
| Approving authority | Program Owner |
| Final document approval | Pending |
| Publication authorization | Pending |
| G2 authorization | Pending |

---
