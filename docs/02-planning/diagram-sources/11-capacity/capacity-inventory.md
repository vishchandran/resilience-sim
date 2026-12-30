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
