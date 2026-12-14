# Enterprise Resilience Simulation Program

### Protecting business continuity, customer trust and transaction integrity

An independent product simulation demonstrating how financial institutions can anticipate, withstand and recover from operational disruptions while protecting critical customer journeys.

## Business Context

Financial services depend on interconnected applications, infrastructure and external service providers. A disruption within any of these dependencies can affect transaction processing, customer experience, operational stability and financial performance.

Traditional component-level monitoring does not always provide a complete picture of business service health.

This program explores an integrated approach to enterprise resilience, connecting technical health with customer outcomes, business impact and recovery effectiveness.

## Business Scope — International Payments

The platform focuses on two critical payment products:

| Product | Business capability |
|---|---|
| Global Money Transfer (GMT) | International remittances and cross-border money transfers |
| International Wire Payments | International bank-to-bank payment processing |

Both products provide the foundation for exploring shared service dependencies, failure propagation, transaction continuity and operational recovery.

## Product Experience

### Customer Banking Simulator

A customer-facing digital banking experience designed to demonstrate how service disruptions affect customer journeys.

- Account and balance inquiries
- International payment initiation
- Transaction processing and status tracking
- Transaction history
- Customer experience during service disruptions and recovery

### Enterprise Resilience Command Centre

A centralized platform designed to provide an integrated view of enterprise resilience through two complementary perspectives.

| Operations View | Business View |
|---|---|
| Application and infrastructure health | Business service health |
| Dependency availability | Customer journey availability |
| Emerging operational risks | Impacted customers and transactions |
| Incident detection and intervention | Estimated financial impact |
| Technical recovery | Business service recovery |
| Operational diagnostics | Transaction integrity and reconciliation |

Both perspectives are powered by the same underlying system activity, enabling operational events to be correlated with business outcomes.

## Resilience Scenarios

| Scenario | Business impact explored |
|---|---|
| Downstream service unavailability | Interrupted payment processing |
| Service latency degradation | Delayed customer transactions |
| Traffic surge and saturation | Reduced service availability |
| Application instance failure | Continuity of customer journeys |
| Database failover | Transaction availability and integrity |
| Processing backlog | Delayed transaction completion |
| Simulated regional outage | Continuity of critical business services |
| Partial transaction failure | Financial integrity and reconciliation |

## Expected Business Outcomes

- Improved visibility into critical business services.
- Earlier detection of emerging disruptions.
- Reduced customer and transaction impact.
- Improved continuity of payment processing.
- Greater confidence in transaction integrity.
- Faster and more effective operational recovery.
- Improved understanding of the financial impact of disruptions.

## Measuring Success

The program will evaluate resilience effectiveness through measurable business and operational outcomes.

| Dimension | Key measures |
|---|---|
| Customer experience | Journey success rate and impacted customers |
| Business continuity | Transaction success rate and disruption duration |
| Operational resilience | Detection, intervention and recovery time |
| Transaction integrity | Lost, duplicate and unreconciled transactions |
| Financial resilience | Estimated financial losses and benefits |
| Recovery assurance | Technical restoration and business recovery |

## Program Status

**Overall program status:** Green

**Current phase:** 03 — Execution (Monitoring & Control)

| Lifecycle phase | Status |
|---|---|
| Program Control Centre | Ongoing |
| Initiation | Closed |
| Planning | Closed |
| Execution | In progress |
| Pre-Production | Not started |
| Production | Not started |
| Warranty | Not started |

G1 and G2 have been approved. Engineering execution is authorized.

The next delivery milestone is M1 — Engineering Foundation.
The next stage gate is G3 — Execution Closure.

[View the Program Command Centre](docs/00-program-governance/GOV-001-command-centre.md)
for current delivery progress, milestones, risks, effort,
schedule and governance status.

## Engineering Delivery

The platform is being implemented incrementally,
with each engineering activity linked to approved
requirements, architecture, acceptance criteria and
validation evidence.

### Engineering progress

The environment and infrastructure foundation has
successfully completed technical acceptance.

Delivered capabilities include:

- ARM64-compatible container infrastructure.
- Isolated DEV, SIT, PREPROD and PROD environments.
- DMZ, private and service-specific data networks.
- Regional traffic routing and health-based load balancing.
- Controlled standby-region traffic eligibility.
- Environment-specific secrets and persistent storage.
- Reproducible infrastructure startup.
- Adaptive infrastructure discovery and network policy validation.
- Automated validation evidence and negative testing.

The next engineering work package establishes reproducible
builds, immutable artifacts and CI/CD foundations.

These capabilities have been validated using foundation
probes. Full banking application functionality, production
capacity and end-to-end resilience remain subject to
subsequent engineering delivery and validation.

## Technology Stack

| Layer | Technology |
|---|---|
| Customer and operations interfaces | React, TypeScript |
| Application services | Python, FastAPI |
| Routing and load balancing | HAProxy |
| Transactional storage | PostgreSQL |
| Caching and messaging | Redis, Redis Streams |
| Container infrastructure | Docker Compose |
| Observability | OpenTelemetry, Prometheus, Loki, Tempo, Grafana |
| Performance and resilience testing | k6, Toxiproxy |
| Engineering automation | Node.js, Bash |
| Governance automation | Python, GitHub Actions |
| Source control and delivery | Git, GitHub |

The technology stack represents the approved target
architecture. Components are implemented and validated
progressively throughout execution.

## Program Documentation

| Artifact | Description |
|---|---|
| [GOV-001 — Program Command Centre](docs/00-program-governance/GOV-001-command-centre.md) | Live program governance and delivery progress |
| [INI-001 — Program Charter](docs/01-initiation/INI-001-program-charter.md) | Business objectives and program authorization |
| [INI-002 — Opportunity and Feasibility](docs/01-initiation/INI-002-opportunity-feasibility-assessment.md) | Business case and feasibility |
| [PLN-001 — Integrated Program Plan](docs/02-planning/PLN-001-integrated-program-plan.md) | Delivery roadmap and execution baseline |
| [PLN-002 — Requirements Specification](docs/02-planning/PLN-002-requirements-specification.md) | Business and technical requirements |
| [PLN-003 — Architecture and Design](docs/02-planning/PLN-003-architecture-and-design.md) | Enterprise architecture and engineering design |
| [PLN-004 — Integrated Test Strategy](docs/02-planning/PLN-004-integrated-test-strategy.md) | Testing and recovery assurance |
| [PLN-005 — TPMO Exception Register](docs/02-planning/PLN-005-tpmo-exception-register.md) | Governance exceptions |
| [Engineering Evidence](docs/03-execution/evidence/) | Execution and technical validation results |

All financial projections and business impact figures
are hypothetical and intended for simulation purposes.
