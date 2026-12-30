### 2.11 Technology Stack, Infrastructure Sizing & Capacity Feasibility

#### 2.11.1 Infrastructure constraints and feasibility

The architecture is designed for a constrained
single-host simulation environment.

| Infrastructure resource | Planning baseline |
|---|---|
| Physical host | Apple Silicon M1 Mac |
| Physical memory | 16 GB |
| Docker CPU allocation | 8 CPUs |
| Docker memory allocation | 7.75 GiB / 7,936 MiB |
| Available disk space at assessment | Approximately 112 GB |
| Deployment platform | Docker Compose |
| Regional model | Two logical simulated regions |
| Environment model | Sequential logical environments |

Host resource availability must be revalidated
before implementation benchmarking.

##### Initial and optimized memory estimates

![CAP-02 — Initial and optimized memory feasibility](assets/architecture/11-capacity/CAP-02-memory-feasibility.svg)

| Measure | Estimated memory |
|---|---:|
| Initial architecture estimate | 9,728 MiB |
| Docker memory allocation | 7,934.289 MiB |
| Initial capacity shortfall | 1,793.711 MiB |
| Optimized architecture estimate | 7,200 MiB |
| Estimated remaining headroom | 734.289 MiB |

The initial estimate exceeded the Docker memory
allocation.

The optimized design reduces the estimated
runtime footprint by 2,912 MiB.

This represents an approximately 29.9 percent
reduction from the initial estimate.

These values are provisional engineering
estimates, not measured container consumption.

##### Approved optimization strategy

| Optimization | Intended benefit |
|---|---|
| Lightweight Python workers | Reduce application process overhead |
| Bounded database connection pools | Reduce connection-related memory pressure |
| Warm standby allocation | Avoid unnecessary standby application replicas |
| Controlled telemetry resources | Limit ingestion and storage overhead |
| ARM64-compatible images | Avoid unnecessary emulation overhead |
| Sequential environments | Avoid concurrent environment duplication |
| Temporary testing profile | Remove testing resources before Warranty |
| Shared logical capabilities | Avoid unnecessary independently deployed services |

Optimization must not remove mandatory
financial-integrity, security, recovery or
resilience scenario requirements.

The two simulated regions remain on the same
physical host.

This design cannot demonstrate protection
against complete physical-host loss.

#### 2.11.2 Component inventory and resource allocation

##### Regional application allocation

![CAP-04 — Regional application instance allocation](assets/architecture/11-capacity/CAP-04-regional-instance-allocation.svg)

The provisional application allocation contains
15 active-region instances, 11 standby-region
instances and three shared instances.

These figures cover the banking and routing
components listed below.

Supporting data, observability, operational
and testing allocations are recorded separately.

##### Banking and routing instance allocation

| Component | Active | Standby | Shared | MiB per instance | Total MiB |
|---|---:|---:|---:|---:|---:|
| Global Router | 0 | 0 | 1 | 32 | 32 |
| Regional Load Balancer | 1 | 1 | 0 | 32 | 64 |
| API Gateway | 2 | 1 | 0 | 64 | 192 |
| Internal Load Balancer | 1 | 1 | 0 | 32 | 64 |
| CIAM | 1 | 1 | 0 | 96 | 192 |
| GMT Service | 2 | 1 | 0 | 96 | 288 |
| Wire Service | 2 | 1 | 0 | 96 | 288 |
| Account and Ledger | 2 | 1 | 0 | 96 | 288 |
| Compliance | 1 | 1 | 0 | 96 | 192 |
| Fraud and Risk | 1 | 1 | 0 | 96 | 192 |
| FX and Pricing | 1 | 1 | 0 | 96 | 192 |
| Reconciliation | 1 | 1 | 0 | 96 | 192 |
| GMT Network Simulator | 0 | 0 | 1 | 96 | 96 |
| Wire Network Simulator | 0 | 0 | 1 | 96 | 96 |
| **Total** | **15** | **11** | **3** | — | **2,368** |

##### Data and messaging allocation

| Component | Allocation units | MiB per unit | Total MiB |
|---|---:|---:|---:|
| PostgreSQL primaries | 10 | 96 | 960 |
| PostgreSQL replicas | 7 | 96 | 672 |
| Redis instances | 2 | 64 | 128 |
| **Subtotal** | — | — | **1,760** |

##### Observability allocation

| Component | Allocation units | MiB per unit | Total MiB |
|---|---:|---:|---:|
| OpenTelemetry Collector | 1 | 128 | 128 |
| Prometheus | 1 | 256 | 256 |
| Loki | 1 | 256 | 256 |
| Tempo | 1 | 256 | 256 |
| Grafana | 1 | 512 | 512 |
| Alertmanager | 1 | 64 | 64 |
| SLO Engine | 1 | 128 | 128 |
| Exporters and watchdog allocation | 1 | 128 | 128 |
| **Subtotal** | — | — | **1,728** |

##### Operational and testing allocation

| Component | Allocation units | MiB per unit | Total MiB |
|---|---:|---:|---:|
| Customer Banking Frontend | 1 | 32 | 32 |
| Command Centre Frontend | 1 | 32 | 32 |
| Command Centre Backend | 1 | 128 | 128 |
| Operational Control Service | 1 | 128 | 128 |
| Deployment Controller | 1 | 64 | 64 |
| Workload Controller | 1 | 64 | 64 |
| Experiment Controller | 1 | 64 | 64 |
| k6 runner | 1 | 256 | 256 |
| Toxiproxy | 1 | 64 | 64 |
| **Subtotal** | — | — | **832** |

##### Consolidated provisional allocation

| Runtime category | Estimated MiB | Share of Docker allocation |
|---|---:|---:|
| Banking and routing | 2,368 | 29.8% |
| Data and messaging | 1,760 | 22.2% |
| Observability | 1,728 | 21.8% |
| Operations and testing | 832 | 10.5% |
| Runtime and security | 512 | 6.5% |
| **Total estimated runtime** | **7,200** | **90.7%** |
| **Remaining estimated headroom** | **734.289** | **9.3%** |
| **Docker allocation** | **7,934.289** | **100%** |

![CAP-03 — Consolidated runtime memory allocation](assets/architecture/11-capacity/CAP-03-runtime-memory-distribution.svg)

The additional 512 MiB allocation represents
provisional runtime and security overhead.

Allocation units do not necessarily correspond
one-to-one with physical containers.

For example, exporters and watchdog capabilities
may require multiple processes or containers.

The detailed Compose deployment inventory remains
an implementation deliverable.

##### Data replication allocation

The optimized estimate includes ten PostgreSQL
primaries and seven PostgreSQL replicas.

The seven proposed replicated database boundaries
are:

| Database boundary | Proposed replication |
|---|---|
| GMT | Synchronous durability |
| Wire | Synchronous durability |
| Account and Ledger | Synchronous durability |
| Compliance | Synchronous durability |
| Fraud and Risk | Synchronous durability |
| GMT Network Simulator | Synchronous durability |
| Wire Network Simulator | Synchronous durability |

The CIAM, FX and Reconciliation databases require
further assessment against applicable protected
data and recovery requirements.

The seven-replica estimate does not establish
that every zero-RPO requirement is satisfied.

##### Outstanding resource allocation gaps

| Area | Outstanding design and validation |
|---|---|
| PostgreSQL | Validate aggressive 96 MiB per-instance estimate |
| Durable messaging | Establish Redis Streams durability and replication footprint |
| Redis | Confirm independent capacity for admission and messaging responsibilities |
| Operational persistence | Allocate durable action, audit and incident storage |
| SLO persistence | Allocate availability and change-history storage |
| Security | Validate certificate, proxy and protected storage overhead |
| Telemetry | Validate full trace coverage and retention footprint |
| Failover | Measure transient resource consumption during promotion |
| Deployment | Measure temporary rolling-replacement capacity |
| Runtime overhead | Verify completeness of the 512 MiB allowance |

No unallocated capability is assumed to have
zero resource consumption.

The 7,200 MiB estimate must be revised when
these allocations are established.

The approved design is not a demonstrated
capacity baseline.

#### 2.11.3 Approved technology stack

![CAP-01 — Technology stack architecture](assets/architecture/11-capacity/CAP-01-technology-stack.svg)

##### Application and domain technologies

| Technology | Responsibility |
|---|---|
| React | Customer and operational user interfaces |
| TypeScript | Typed frontend implementation |
| Python | Banking and supporting service implementation |
| FastAPI | Application and operational APIs |
| Pydantic | Request, response and configuration validation |
| SQLAlchemy | Service-owned database interaction |

##### Persistence and infrastructure

| Technology | Responsibility |
|---|---|
| PostgreSQL | Authoritative relational persistence |
| Alembic | Versioned service-owned database migrations |
| Redis | Rate limiting and applicable shared transient state |
| Redis Streams | Durable asynchronous messaging design |
| HAProxy Community | Global and regional traffic-routing simulation |
| FastAPI Gateway | Banking API routing and admission controls |
| Docker Compose | Local container orchestration |

Redis Streams durability depends on the
configured persistence, acknowledgement,
replication and recovery policies.

Redis Streams selection alone does not establish
zero acknowledged-message loss.

##### Security technologies

| Technology | Responsibility |
|---|---|
| JWT | Signed access tokens |
| JWKS | Public verification-key distribution |
| Argon2id | Protected password hashing |
| OpenSSL | Local certificate and trust provisioning |
| Docker Compose secrets | Scoped runtime secret access |
| TLS and mTLS | Protected customer and service communication |

##### Observability technologies

| Technology | Responsibility |
|---|---|
| OpenTelemetry | Instrumentation and telemetry collection |
| Prometheus | Metrics and rule evaluation |
| Loki | Structured log storage |
| Tempo | Distributed trace storage |
| Grafana | Engineering visualization |
| Alertmanager | Metrics-based alert routing |
| Server-Sent Events | Live Command Centre updates |

##### Simulation, testing and delivery

| Technology | Responsibility |
|---|---|
| k6 | Actual authenticated banking workload generation |
| Toxiproxy | Controlled network failure injection |
| Pytest | Backend and domain testing |
| Playwright | Browser-based customer journey testing |
| GitHub | Source control and governance artifacts |
| GitHub Actions | Continuous integration |
| GitHub Container Registry | Versioned image distribution |
| Visual Studio Code | Local engineering workspace |

##### Technology selection rationale

| Decision | Rationale |
|---|---|
| Python and FastAPI | Lightweight implementation and modular service boundaries |
| PostgreSQL | Transactional integrity and relational financial records |
| Redis Streams | Reduced infrastructure footprint compared with a separate large messaging platform |
| HAProxy | Lightweight configurable traffic management |
| OpenTelemetry stack | Correlated metrics, logs and traces |
| Docker Compose | Manageable single-host deployment |
| GitHub-based delivery | Versioned source, configuration and validation evidence |

The technology stack prioritizes architectural
learning, operational realism and manageable
local infrastructure.

##### Technologies excluded from the baseline

| Technology or capability | Treatment |
|---|---|
| Kubernetes | Not required for the local deployment model |
| Kafka | Not included in the approved messaging baseline |
| Service mesh | Direct service security and resilience controls instead |
| Vault | Simplified local secret management |
| Cloud KMS and HSM | Outside approved simulation scope |
| Elasticsearch | Loki selected for log aggregation |
| Public cloud infrastructure | Not required for the baseline |
| AI-driven operational decisions | Not included |

These exclusions reduce implementation and
operational complexity.

They do not remove the underlying security,
durability or recovery requirements.

##### Licensing and cost assumptions

The technology baseline intends to use
community, open-source or applicable free-use
editions.

Redis 8 may be used under its applicable
AGPL licensing option, subject to version
and license confirmation.

Docker Desktop personal-use eligibility,
GitHub usage limits, container registry
allowances and applicable tool licenses
require verification before implementation.

The expected incremental software licensing
cost is CAD 0 under the personal simulation
usage assumptions.

This is a planning assumption, not a
verified licensing assessment or enterprise
production cost estimate.

Exact technology versions and image digests
will be established through implementation
configuration and release manifests.

#### 2.11.4 Capacity validation and remediation strategy

##### Incremental benchmarking

![CAP-05 — Incremental capacity validation](assets/architecture/11-capacity/CAP-05-incremental-capacity-validation.svg)

Capacity feasibility is validated incrementally
rather than deploying the complete architecture
before measuring its resource consumption.

| Stage | Validation scope |
|---|---|
| 1 | Host and Docker resource baseline |
| 2 | Core infrastructure and persistence |
| 3 | Banking services and critical customer journeys |
| 4 | Observability and operational controls |
| 5 | Regional standby and database replication |
| 6 | Complete runtime resource footprint |
| 7 | Sustained 100 TPS workload |
| 8 | Peak 250 TPS workload |
| 9 | Stress 500 TPS workload |
| 10 | All eight resilience scenarios |

Each stage requires applicable resource,
performance, security and financial-integrity
checks before progression.

The initial infrastructure and banking
benchmarks are early execution milestones.

##### Resource validation thresholds

| Measure | Normal workload | Peak workload |
|---|---:|---:|
| Docker memory utilization | At most 80% | At most 90% |
| Docker CPU utilization | At most 70% | At most 85% |
| Remaining host disk space | At least 20 GB | At least 20 GB |
| Out-of-memory termination | Zero | Zero |
| Financial data loss | Zero | Zero |
| Unintended telemetry loss | Zero | Zero |

The approved 500 TPS stress workload must
demonstrate controlled degradation, safe
containment and recovery.

Financial-integrity and mandatory security
requirements remain applicable during stress.

Telemetry recovery-point and payment trace
coverage requirements remain applicable
according to their defined measurement scope.

##### Estimated allocation versus utilization thresholds

The optimized estimate of 7,200 MiB represents
90.7 percent of the Docker memory allocation.

This exceeds the normal-workload utilization
threshold of 80 percent if the entire estimated
allocation is consumed simultaneously.

It remains below the 90 percent peak-workload
threshold.

Estimated allocation and actual measured
runtime consumption are distinct measures.

| Measure | MiB |
|---|---:|
| Normal-workload threshold | 6,347.431 |
| Peak-workload threshold | 7,140.860 |
| Optimized estimated allocation | 7,200 |
| Difference above normal threshold | 852.569 |
| Difference above peak threshold | 59.140 |

The narrow estimated margin and outstanding
resource allocation gaps establish a material
capacity feasibility risk.

##### Benchmark evidence

| Evidence | Required measurement |
|---|---|
| Memory | Per-container and aggregate working-set consumption |
| CPU | Per-component and aggregate utilization |
| Disk | Persistent volumes, WAL, telemetry and remaining capacity |
| Connections | Application and database pool pressure |
| Throughput | Attempted, admitted, accepted and completed rates |
| Latency | Applicable P50, P95 and P99 measurements |
| Errors | Technical failures, throttling and timeout rates |
| Messaging | Queue depth, lag and oldest-message age |
| Replication | Lag, durability and promotion readiness |
| Telemetry | Ingestion latency, coverage, loss and overhead |
| Recovery | Independent technical and business recovery |
| Integrity | Duplicate, lost and inconsistent financial operations |

Benchmark evidence must identify the runtime
configuration, workload profile, measurement
duration and applicable component versions.

##### Capacity remediation sequence

![CAP-06 — Capacity remediation decision flow](assets/architecture/11-capacity/CAP-06-capacity-remediation.svg)

Remediation follows the approved order:

1. Tune application workers and connection pools.
2. Tune database and telemetry resource usage.
3. Optimize standby and temporary runtime allocation.
4. Assess safe Docker resource adjustments.
5. Assess physical deployment consolidation.
6. Escalate material constraints for explicit approval.

Physical consolidation may reduce process
overhead but must preserve approved logical
ownership and required failure isolation.

Any material architectural deviation requires
documented assessment and approval.

Performance targets, security controls,
financial-integrity requirements and mandatory
resilience scenarios must not be silently
removed to achieve capacity feasibility.

##### Capacity and feasibility risks

| Risk | Initial rating | Required treatment |
|---|---|---|
| Shared-host memory capacity | High | Early incremental benchmarking |
| Zero-RPO feasibility | High | Validate persistence, replication and acknowledgement |
| Delivery effort | High | Prioritize dependency-driven implementation |
| Full trace coverage under stress | Medium-High | Measure instrumentation and ingestion overhead |
| ARM64 image compatibility | Medium | Validate pinned images and dependencies |

Risk ratings remain subject to the integrated
program risk assessment.

Architecture approval does not close these
risks or establish demonstrated feasibility.

##### Architecture validation register

| Reference | Outstanding validation |
|---|---|
| CAP-V01 | Host and Docker resource baseline |
| CAP-V02 | Component-level measured memory consumption |
| CAP-V03 | PostgreSQL instance and connection-pool feasibility |
| CAP-V04 | Durable messaging resource and recovery allocation |
| CAP-V05 | Operational, SLO and audit persistence allocation |
| CAP-V06 | ARM64 compatibility |
| CAP-V07 | Sustained 100 TPS workload |
| CAP-V08 | Peak 250 TPS workload |
| CAP-V09 | Stress 500 TPS controlled degradation |
| CAP-V10 | Full payment trace coverage |
| CAP-V11 | Regional failover and transient resource consumption |
| CAP-V12 | Rolling deployment resource consumption |
| CAP-V13 | Persistent storage growth and retention |
| CAP-V14 | Testing-plane removal resource savings |
| CAP-V15 | Applicable software licensing and usage limits |

All capacity estimates remain provisional
until supported by execution evidence.

No approved requirement is relaxed by the
technology or capacity assessment.

---
