# WBS — Delivery and Execution Tracker

[Command Centre](GOV-001-command-centre.md) · [CSV export](wbs-execution.csv)

Generated from the authoritative WBS register. Dates: DD-MMM-YY. Effort: hours. Parent activities are bold.

| WBS ID | WS/Rlse | Status | Activity | Plan Start | Plan End | Act Start | Act End | Plan (h) | Actual (h) | Buffer (h) | Depends On |
|---|---|---|---|---|---|---|---|---:|---:|---:|---|
| LIFE‑G1 | R1 | Complete | G1 — Initiation authorization | 08‑Dec‑26 | 08‑Dec‑26 | 08‑Dec‑26 | 08‑Dec‑26 | 0.0 | — | — | — |
| PLAN‑1 | R1 | Complete | Requirements and architecture approved | 14‑Dec‑26 | 14‑Dec‑26 | 09‑Dec‑26 | 14‑Dec‑26 | 0.0 | — | — | LIFE‑G1 |
| PLAN‑2 | R1 | Complete | Integrated plan and traceability review | 14‑Dec‑26 | 14‑Dec‑26 | 09‑Dec‑26 | 14‑Dec‑26 | 0.0 | — | — | PLAN‑1 |
| PLAN‑3 | R1 | Complete | Governance exception closure and G2 readiness | 14‑Dec‑26 | 14‑Dec‑26 | 09‑Dec‑26 | 14‑Dec‑26 | 0.0 | — | — | PLAN‑2 |
| LIFE‑G2 | R1 | Complete | G2 — Planning baseline approval | 14‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 0.0 | — | — | PLAN‑3 |
| **WBS‑004** | **WS06/⁠R1** | **Blocked** | **Telemetry foundation** | **18‑Dec‑26** | **08‑Jan‑27** | **21‑Dec‑26** | **—** | **9.0** | **7.8** | **—** | **—** |
| WBS‑004.01 | WS06/⁠R1 | Complete | Configure OTel SDK and collector | 18‑Dec‑26 | 18‑Dec‑26 | 21‑Dec‑26 | 23‑Dec‑26 | 3.0 | 4.0 | — | WBS‑001.05; WBS‑003.04 |
| WBS‑004.02 | WS06/⁠R1 | Blocked | Configure Prometheus Loki Tempo and Grafana | 08‑Jan‑27 | 08‑Jan‑27 | 23‑Dec‑26 | — | 3.0 | 1.5 | — | WBS‑004.01 |
| WBS‑004.03 | WS06/⁠R1 | Blocked | Verify telemetry correlation and resource limits | 08‑Jan‑27 | 08‑Jan‑27 | 23‑Dec‑26 | — | 3.0 | 2.3 | — | WBS‑004.02 |
| **WBS‑001** | **WS01/⁠R1** | **Complete** | **Compose environments and network boundaries** | **14‑Dec‑26** | **15‑Dec‑26** | **14‑Dec‑26** | **14‑Dec‑26** | **13.0** | **8.5** | **—** | **—** |
| WBS‑001.01 | WS01/⁠R1 | Complete | Define Compose environment and service inventory | 14‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 2.0 | 0.5 | — | LIFE‑G2 |
| WBS‑001.02 | WS01/⁠R1 | Complete | Configure DMZ private and data networks | 14‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 3.0 | 2.5 | — | WBS‑001.01 |
| WBS‑001.03 | WS01/⁠R1 | Complete | Configure regional routing and health probes | 14‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 3.0 | 1.5 | — | WBS‑001.02 |
| WBS‑001.04 | WS01/⁠R1 | Complete | Create isolated environment volumes and secrets | 15‑Dec‑26 | 15‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 3.0 | 1.5 | — | WBS‑001.03 |
| WBS‑001.05 | WS01/⁠R1 | Complete | Verify network boundaries and reproducible startup | 15‑Dec‑26 | 15‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 2.0 | 2.5 | — | WBS‑001.04 |
| **WBS‑002** | **WS02/⁠R1** | **Complete** | **Build pipeline and immutable artifact foundation** | **15‑Dec‑26** | **17‑Dec‑26** | **14‑Dec‑26** | **15‑Dec‑26** | **12.0** | **13.0** | **—** | **—** |
| WBS‑002.01 | WS02/⁠R1 | Complete | Configure repository checks and PR workflow | 15‑Dec‑26 | 15‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 2.0 | 1.5 | — | WBS‑001.05 |
| WBS‑002.02 | WS02/⁠R1 | Complete | Build ARM64 images and pin dependencies | 15‑Dec‑26 | 16‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 3.0 | 2.5 | — | WBS‑002.01 |
| WBS‑002.03 | WS02/⁠R1 | Complete | Publish immutable image manifests | 16‑Dec‑26 | 16‑Dec‑26 | 14‑Dec‑26 | 14‑Dec‑26 | 2.0 | 1.0 | — | WBS‑002.02 |
| WBS‑002.04 | WS02/⁠R1 | Complete | Configure unit and security CI checks | 16‑Dec‑26 | 16‑Dec‑26 | 14‑Dec‑26 | 15‑Dec‑26 | 3.0 | 7.0 | — | WBS‑002.03 |
| WBS‑002.05 | WS02/⁠R1 | Complete | Verify clean build and promotion | 16‑Dec‑26 | 17‑Dec‑26 | 15‑Dec‑26 | 15‑Dec‑26 | 2.0 | 1.0 | — | WBS‑002.04 |
| **WBS‑003** | **WS05/⁠R1** | **Complete** | **Identity and certificate foundation** | **17‑Dec‑26** | **18‑Dec‑26** | **17‑Dec‑26** | **20‑Dec‑26** | **12.0** | **7.7** | **—** | **—** |
| WBS‑003.01 | WS05/⁠R1 | Complete | Implement CIAM customer and workforce token flows | 17‑Dec‑26 | 17‑Dec‑26 | 17‑Dec‑26 | 18‑Dec‑26 | 4.0 | 4.4 | — | WBS‑001.05; WBS‑002.05 |
| WBS‑003.02 | WS05/⁠R1 | Complete | Configure dev CA and instance certificate issuance | 17‑Dec‑26 | 17‑Dec‑26 | 18‑Dec‑26 | 18‑Dec‑26 | 3.0 | 1.5 | — | WBS‑003.01 |
| WBS‑003.03 | WS05/⁠R1 | Complete | Configure gateway JWT and JWKS validation | 18‑Dec‑26 | 18‑Dec‑26 | 20‑Dec‑26 | 20‑Dec‑26 | 3.0 | 1.0 | — | WBS‑003.02 |
| WBS‑003.04 | WS05/⁠R1 | Complete | Validate TLS and identity boundaries | 18‑Dec‑26 | 18‑Dec‑26 | 20‑Dec‑26 | 20‑Dec‑26 | 2.0 | 0.8 | — | WBS‑003.03 |
| **WBS‑005** | **WS10/⁠R1** | **Complete** | **ARM64 and resource feasibility benchmarks** | **21‑Dec‑26** | **22‑Dec‑26** | **23‑Dec‑26** | **23‑Dec‑26** | **9.0** | **0.6** | **—** | **—** |
| WBS‑005.01 | WS10/⁠R1 | Complete | Measure idle and peak container memory | 21‑Dec‑26 | 22‑Dec‑26 | 23‑Dec‑26 | 23‑Dec‑26 | 3.0 | 0.3 | — | WBS‑001.05; WBS‑002.05; WBS‑004.03 |
| WBS‑005.02 | WS10/⁠R1 | Complete | Benchmark ARM64 CPU and storage | 22‑Dec‑26 | 22‑Dec‑26 | 23‑Dec‑26 | 23‑Dec‑26 | 3.0 | 0.2 | — | WBS‑005.01 |
| WBS‑005.03 | WS10/⁠R1 | Complete | Tune resource limits and document feasibility | 22‑Dec‑26 | 22‑Dec‑26 | 23‑Dec‑26 | 23‑Dec‑26 | 3.0 | 0.2 | — | WBS‑005.02 |
| **WBS‑006** | **WS04/⁠R1** | **Complete** | **Service schemas and ledger reservation atomicity** | **22‑Dec‑26** | **25‑Dec‑26** | **23‑Dec‑26** | **24‑Dec‑26** | **19.0** | **4.5** | **—** | **—** |
| WBS‑006.01 | WS04/⁠R1 | Complete | Define service-owned schemas and migrations | 22‑Dec‑26 | 23‑Dec‑26 | 23‑Dec‑26 | 23‑Dec‑26 | 4.0 | 1.0 | — | LIFE‑M1; WBS‑001.05; WBS‑005.03 |
| WBS‑006.02 | WS04/⁠R1 | Complete | Implement ledger accounts and balanced postings | 23‑Dec‑26 | 23‑Dec‑26 | 23‑Dec‑26 | 23‑Dec‑26 | 4.0 | 1.0 | — | WBS‑006.01 |
| WBS‑006.03 | WS04/⁠R1 | Complete | Implement atomic reservation and release | 23‑Dec‑26 | 24‑Dec‑26 | 23‑Dec‑26 | 23‑Dec‑26 | 4.0 | 0.5 | — | WBS‑006.02 |
| WBS‑006.04 | WS04/⁠R1 | Complete | Implement atomic debit clearing credit and reservation consumption | 24‑Dec‑26 | 24‑Dec‑26 | 23‑Dec‑26 | 23‑Dec‑26 | 4.0 | 0.5 | — | WBS‑006.03 |
| WBS‑006.05 | WS04/⁠R1 | Complete | Test concurrent reservations and accounting invariants | 24‑Dec‑26 | 25‑Dec‑26 | 23‑Dec‑26 | 24‑Dec‑26 | 3.0 | 1.5 | — | WBS‑006.04 |
| **WBS‑007** | **WS03/⁠R1** | **Complete** | **Customer journeys and API contracts** | **25‑Dec‑26** | **29‑Dec‑26** | **24‑Dec‑26** | **27‑Dec‑26** | **17.0** | **14.0** | **—** | **—** |
| WBS‑007.01 | WS03/⁠R1 | Complete | Define banking API contracts and errors | 25‑Dec‑26 | 25‑Dec‑26 | 24‑Dec‑26 | 24‑Dec‑26 | 3.0 | 1.0 | — | WBS‑003.04; WBS‑006.05 |
| WBS‑007.02 | WS03/⁠R1 | Complete | Implement balance and history APIs | 25‑Dec‑26 | 25‑Dec‑26 | 25‑Dec‑26 | 25‑Dec‑26 | 3.0 | 2.0 | — | WBS‑007.01 |
| WBS‑007.03 | WS03/⁠R1 | Complete | Build customer login and account UI | 28‑Dec‑26 | 28‑Dec‑26 | 26‑Dec‑26 | 26‑Dec‑26 | 4.0 | 4.0 | — | WBS‑007.02 |
| WBS‑007.04 | WS03/⁠R1 | Complete | Build GMT and Wire submission and status UI | 28‑Dec‑26 | 28‑Dec‑26 | 26‑Dec‑26 | 26‑Dec‑26 | 4.0 | 4.0 | — | WBS‑007.03 |
| WBS‑007.05 | WS03/⁠R1 | Complete | Validate customer journeys | 29‑Dec‑26 | 29‑Dec‑26 | 27‑Dec‑26 | 27‑Dec‑26 | 3.0 | 3.0 | — | WBS‑007.04 |
| **WBS‑008** | **WS03/⁠R1** | **Planned** | **Compliance fraud and FX services** | **29‑Dec‑26** | **30‑Dec‑26** | **—** | **—** | **15.0** | **—** | **—** | **—** |
| WBS‑008.01 | WS03/⁠R1 | Planned | Implement mandatory AML and enhanced screening | 29‑Dec‑26 | 29‑Dec‑26 | — | — | 4.0 | — | — | WBS‑007.05 |
| WBS‑008.02 | WS03/⁠R1 | Planned | Implement shared fraud profile and stale handling | 29‑Dec‑26 | 29‑Dec‑26 | — | — | 4.0 | — | — | WBS‑008.01 |
| WBS‑008.03 | WS03/⁠R1 | Planned | Implement FX quotes expiry and reconfirmation | 29‑Dec‑26 | 30‑Dec‑26 | — | — | 4.0 | — | — | WBS‑008.02 |
| WBS‑008.04 | WS03/⁠R1 | Planned | Test screening bypass rules and cross-product flags | 30‑Dec‑26 | 30‑Dec‑26 | — | — | 3.0 | — | — | WBS‑008.03 |
| **WBS‑009** | **WS04/⁠R1** | **Planned** | **Outbox inbox and idempotency** | **30‑Dec‑26** | **31‑Dec‑26** | **—** | **—** | **14.0** | **—** | **—** | **—** |
| WBS‑009.01 | WS04/⁠R1 | Planned | Implement client idempotency and payload conflict checks | 30‑Dec‑26 | 30‑Dec‑26 | — | — | 3.0 | — | — | WBS‑008.04 |
| WBS‑009.02 | WS04/⁠R1 | Planned | Implement transactional outbox and durable submission intent | 30‑Dec‑26 | 30‑Dec‑26 | — | — | 4.0 | — | — | WBS‑009.01 |
| WBS‑009.03 | WS04/⁠R1 | Planned | Implement inbox deduplication and consumer acknowledgement | 30‑Dec‑26 | 31‑Dec‑26 | — | — | 4.0 | — | — | WBS‑009.02 |
| WBS‑009.04 | WS04/⁠R1 | Planned | Test crash replay and duplicate prevention | 31‑Dec‑26 | 31‑Dec‑26 | — | — | 3.0 | — | — | WBS‑009.03 |
| **WBS‑010** | **WS03/⁠R1** | **Planned** | **GMT normal and degraded processing** | **31‑Dec‑26** | **05‑Jan‑27** | **—** | **—** | **19.0** | **—** | **—** | **—** |
| WBS‑010.01 | WS03/⁠R1 | Planned | Implement GMT validation and screening orchestration | 31‑Dec‑26 | 31‑Dec‑26 | — | — | 4.0 | — | — | WBS‑009.04 |
| WBS‑010.02 | WS03/⁠R1 | Planned | Integrate FX reservation and ledger commitment | 31‑Dec‑26 | 04‑Jan‑27 | — | — | 4.0 | — | — | WBS‑010.01 |
| WBS‑010.03 | WS03/⁠R1 | Planned | Implement GMT network adapter and durable acceptance | 04‑Jan‑27 | 04‑Jan‑27 | — | — | 4.0 | — | — | WBS‑010.02 |
| WBS‑010.04 | WS03/⁠R1 | Planned | Implement pending unknown and confirmed failure handling | 04‑Jan‑27 | 04‑Jan‑27 | — | — | 4.0 | — | — | WBS‑010.03 |
| WBS‑010.05 | WS03/⁠R1 | Planned | Test GMT normal degraded and compensation paths | 04‑Jan‑27 | 05‑Jan‑27 | — | — | 3.0 | — | — | WBS‑010.04 |
| **WBS‑012** | **WS03/⁠R1⁠+⁠R2** | **Planned** | **Reconciliation and customer status history** | **05‑Jan‑27** | **16‑Feb‑27** | **—** | **—** | **21.0** | **—** | **—** | **—** |
| WBS‑012.01 | WS03/⁠R1 | Planned | Implement authoritative reconciliation APIs — GMT scope | 05‑Jan‑27 | 05‑Jan‑27 | — | — | 4.0 | — | — | WBS‑010.05 |
| WBS‑012.02 | WS03/⁠R1 | Planned | Implement scheduled and on-demand reconciliation — GMT scope | 05‑Jan‑27 | 05‑Jan‑27 | — | — | 3.0 | — | — | WBS‑012.01 |
| WBS‑012.03 | WS03/⁠R1 | Planned | Implement customer status history and escalation — GMT scope | 05‑Jan‑27 | 06‑Jan‑27 | — | — | 3.0 | — | — | WBS‑012.02 |
| WBS‑012.04 | WS03/⁠R1 | Planned | Test external success with accounting failure — GMT scope | 06‑Jan‑27 | 06‑Jan‑27 | — | — | 3.0 | — | — | WBS‑012.03 |
| WBS‑012.01‑R2 | WS03/⁠R2 | Planned | Implement authoritative reconciliation APIs — Wire extension and cumulative validation | 12‑Feb‑27 | 12‑Feb‑27 | — | — | 2.0 | — | — | WBS‑011.05 |
| WBS‑012.02‑R2 | WS03/⁠R2 | Planned | Implement scheduled and on-demand reconciliation — Wire extension and cumulative validation | 12‑Feb‑27 | 16‑Feb‑27 | — | — | 2.0 | — | — | WBS‑012.01‑R2 |
| WBS‑012.03‑R2 | WS03/⁠R2 | Planned | Implement customer status history and escalation — Wire extension and cumulative validation | 16‑Feb‑27 | 16‑Feb‑27 | — | — | 2.0 | — | — | WBS‑012.02‑R2 |
| WBS‑012.04‑R2 | WS03/⁠R2 | Planned | Test external success with accounting failure — Wire extension and cumulative validation | 16‑Feb‑27 | 16‑Feb‑27 | — | — | 2.0 | — | — | WBS‑012.03‑R2 |
| LIFE‑M1 | R1 | Blocked | Foundation ready | 08‑Jan‑27 | 08‑Jan‑27 | — | — | 0.0 | — | — | WBS‑004.03; WBS‑005.03 |
| **WBS‑013** | **WS04/⁠R1** | **Planned** | **Replication and financial integrity validation** | **08‑Jan‑27** | **11‑Jan‑27** | **—** | **—** | **14.0** | **—** | **—** | **—** |
| WBS‑013.01 | WS04/⁠R1 | Planned | Configure ledger and critical service replication | 08‑Jan‑27 | 08‑Jan‑27 | — | — | 4.0 | — | — | LIFE‑M1 |
| WBS‑013.02 | WS04/⁠R1 | Planned | Implement acknowledged durability checks | 08‑Jan‑27 | 08‑Jan‑27 | — | — | 3.0 | — | — | WBS‑013.01 |
| WBS‑013.03 | WS04/⁠R1 | Planned | Validate replica catch-up and fencing prerequisites | 08‑Jan‑27 | 11‑Jan‑27 | — | — | 3.0 | — | — | WBS‑013.02 |
| WBS‑013.04 | WS04/⁠R1 | Planned | Test financial integrity and zero acknowledged loss | 11‑Jan‑27 | 11‑Jan‑27 | — | — | 4.0 | — | — | WBS‑013.03 |
| **WBS‑014** | **WS06/⁠R1** | **Planned** | **Correlated metrics logs traces and alerts** | **11‑Jan‑27** | **12‑Jan‑27** | **—** | **—** | **17.0** | **—** | **—** | **—** |
| WBS‑014.01 | WS06/⁠R1 | Planned | Instrument payment spans and correlation IDs | 11‑Jan‑27 | 11‑Jan‑27 | — | — | 4.0 | — | — | WBS‑013.04; WBS‑004.03 |
| WBS‑014.02 | WS06/⁠R1 | Planned | Implement service and dependency metrics | 11‑Jan‑27 | 11‑Jan‑27 | — | — | 3.0 | — | — | WBS‑014.01 |
| WBS‑014.03 | WS06/⁠R1 | Planned | Implement structured logs and trace linkage | 12‑Jan‑27 | 12‑Jan‑27 | — | — | 3.0 | — | — | WBS‑014.02 |
| WBS‑014.04 | WS06/⁠R1 | Planned | Configure direct alerts and independent notification | 12‑Jan‑27 | 12‑Jan‑27 | — | — | 4.0 | — | — | WBS‑014.03 |
| WBS‑014.05 | WS06/⁠R1 | Planned | Validate detection visibility and telemetry overhead | 12‑Jan‑27 | 12‑Jan‑27 | — | — | 3.0 | — | — | WBS‑014.04 |
| **WBS‑015** | **WS06/⁠R1** | **Planned** | **SLO error budgets and durable audit** | **12‑Jan‑27** | **14‑Jan‑27** | **—** | **—** | **14.0** | **—** | **—** | **—** |
| WBS‑015.01 | WS06/⁠R1 | Planned | Implement SLO and error-budget calculations | 12‑Jan‑27 | 13‑Jan‑27 | — | — | 4.0 | — | — | WBS‑014.05 |
| WBS‑015.02 | WS06/⁠R1 | Planned | Implement planned change and experiment classification | 13‑Jan‑27 | 13‑Jan‑27 | — | — | 3.0 | — | — | WBS‑015.01 |
| WBS‑015.03 | WS06/⁠R1 | Planned | Implement durable mandatory audit and retention | 13‑Jan‑27 | 13‑Jan‑27 | — | — | 4.0 | — | — | WBS‑015.02 |
| WBS‑015.04 | WS06/⁠R1 | Planned | Test stale telemetry and audit outage behavior | 13‑Jan‑27 | 14‑Jan‑27 | — | — | 3.0 | — | — | WBS‑015.03 |
| **WBS‑016** | **WS08/⁠R1** | **Planned** | **Executive overview topology and observability UI** | **14‑Jan‑27** | **15‑Jan‑27** | **—** | **—** | **18.0** | **—** | **—** | **—** |
| WBS‑016.01 | WS08/⁠R1 | Planned | Build executive overview and business status tiles | 14‑Jan‑27 | 14‑Jan‑27 | — | — | 4.0 | — | — | WBS‑015.04 |
| WBS‑016.02 | WS08/⁠R1 | Planned | Build service topology and dependency drilldown | 14‑Jan‑27 | 14‑Jan‑27 | — | — | 4.0 | — | — | WBS‑016.01 |
| WBS‑016.03 | WS08/⁠R1 | Planned | Build metrics logs traces navigation | 14‑Jan‑27 | 15‑Jan‑27 | — | — | 4.0 | — | — | WBS‑016.02 |
| WBS‑016.04 | WS08/⁠R1 | Planned | Implement REST SSE freshness and access controls | 15‑Jan‑27 | 15‑Jan‑27 | — | — | 4.0 | — | — | WBS‑016.03 |
| WBS‑016.05 | WS08/⁠R1 | Planned | Validate dashboard responsive layout | 15‑Jan‑27 | 15‑Jan‑27 | — | — | 2.0 | — | — | WBS‑016.04 |
| **WBS‑017** | **WS05/⁠R1** | **Planned** | **Service authorization and distributed revocation** | **15‑Jan‑27** | **18‑Jan‑27** | **—** | **—** | **15.0** | **—** | **—** | **—** |
| WBS‑017.01 | WS05/⁠R1 | Planned | Implement service mTLS authorization policies | 15‑Jan‑27 | 15‑Jan‑27 | — | — | 4.0 | — | — | WBS‑016.05 |
| WBS‑017.02 | WS05/⁠R1 | Planned | Implement durable session revocation distribution | 18‑Jan‑27 | 18‑Jan‑27 | — | — | 4.0 | — | — | WBS‑017.01 |
| WBS‑017.03 | WS05/⁠R1 | Planned | Implement instance credential revocation and connection termination | 18‑Jan‑27 | 18‑Jan‑27 | — | — | 4.0 | — | — | WBS‑017.02 |
| WBS‑017.04 | WS05/⁠R1 | Planned | Test stale revocation and unauthorized access | 18‑Jan‑27 | 18‑Jan‑27 | — | — | 3.0 | — | — | WBS‑017.03 |
| **WBS‑018** | **WS10/⁠R1** | **Planned** | **Test catalogue and synthetic fixtures** | **18‑Jan‑27** | **19‑Jan‑27** | **—** | **—** | **10.0** | **—** | **—** | **—** |
| WBS‑018.01 | WS10/⁠R1 | Planned | Define test catalogue and evidence schema | 18‑Jan‑27 | 19‑Jan‑27 | — | — | 3.0 | — | — | WBS‑017.04 |
| WBS‑018.02 | WS10/⁠R1 | Planned | Create synthetic fixtures and environment reset | 19‑Jan‑27 | 19‑Jan‑27 | — | — | 3.0 | — | — | WBS‑018.01 |
| WBS‑018.03 | WS10/⁠R1 | Planned | Implement contract and critical domain test harness | 19‑Jan‑27 | 19‑Jan‑27 | — | — | 4.0 | — | — | WBS‑018.02 |
| **WBS‑019** | **WS07/⁠R1** | **Planned** | **Timeout retry isolation and scaling controls** | **19‑Jan‑27** | **21‑Jan‑27** | **—** | **—** | **15.0** | **—** | **—** | **—** |
| WBS‑019.01 | WS07/⁠R1 | Planned | Implement bounded retries timeouts and jitter | 19‑Jan‑27 | 20‑Jan‑27 | — | — | 4.0 | — | — | WBS‑018.03 |
| WBS‑019.02 | WS07/⁠R1 | Planned | Implement circuit breakers bulkheads and backpressure | 20‑Jan‑27 | 20‑Jan‑27 | — | — | 4.0 | — | — | WBS‑019.01 |
| WBS‑019.03 | WS07/⁠R1 | Planned | Implement horizontal scaling and readiness controls | 20‑Jan‑27 | 20‑Jan‑27 | — | — | 4.0 | — | — | WBS‑019.02 |
| WBS‑019.04 | WS07/⁠R1 | Planned | Validate retry amplification and capacity | 20‑Jan‑27 | 21‑Jan‑27 | — | — | 3.0 | — | — | WBS‑019.03 |
| **WBS‑021** | **WS05/⁠R1** | **Planned** | **Security detection and containment controls** | **21‑Jan‑27** | **22‑Jan‑27** | **—** | **—** | **15.0** | **—** | **—** | **—** |
| WBS‑021.01 | WS05/⁠R1 | Planned | Implement security detection rules and incident grouping | 21‑Jan‑27 | 21‑Jan‑27 | — | — | 4.0 | — | — | WBS‑019.04 |
| WBS‑021.02 | WS05/⁠R1 | Planned | Implement targeted routing and network isolation | 21‑Jan‑27 | 21‑Jan‑27 | — | — | 4.0 | — | — | WBS‑021.01 |
| WBS‑021.03 | WS05/⁠R1 | Planned | Implement authorized OCS containment and audit | 21‑Jan‑27 | 22‑Jan‑27 | — | — | 4.0 | — | — | WBS‑021.02 |
| WBS‑021.04 | WS05/⁠R1 | Planned | Verify isolation independently and preserve evidence | 22‑Jan‑27 | 22‑Jan‑27 | — | — | 3.0 | — | — | WBS‑021.03 |
| **WBS‑022** | **WS08/⁠R1⁠+⁠R2⁠+⁠R3** | **Planned** | **Traffic experiments and recovery modules** | **22‑Jan‑27** | **03‑Mar‑27** | **—** | **—** | **15.0** | **—** | **—** | **—** |
| WBS‑022.02 | WS08/⁠R1 | Planned | Build experiment controls and safety stops | 22‑Jan‑27 | 22‑Jan‑27 | — | — | 4.0 | — | — | WBS‑021.04 |
| WBS‑022.01 | WS08/⁠R2 | Planned | Build traffic management and scaling UI | 16‑Feb‑27 | 17‑Feb‑27 | — | — | 4.0 | — | — | WBS‑012.04‑R2 |
| WBS‑022.03 | WS08/⁠R3 | Planned | Build recovery readiness and authorization UI | 02‑Mar‑27 | 03‑Mar‑27 | — | — | 4.0 | — | — | WBS‑020.05 |
| WBS‑022.04 | WS08/⁠R3 | Planned | Validate role restrictions and action feedback | 03‑Mar‑27 | 03‑Mar‑27 | — | — | 3.0 | — | — | WBS‑022.03 |
| **WBS‑023** | **WS09/⁠R1** | **Planned** | **Workload and fault injection preparation** | **22‑Jan‑27** | **25‑Jan‑27** | **—** | **—** | **9.0** | **—** | **—** | **—** |
| WBS‑023.01 | WS09/⁠R1 | Planned | Implement k6 workload mixes and fixtures | 22‑Jan‑27 | 25‑Jan‑27 | — | — | 3.0 | — | — | WBS‑022.02 |
| WBS‑023.02 | WS09/⁠R1 | Planned | Configure Toxiproxy fault controls | 25‑Jan‑27 | 25‑Jan‑27 | — | — | 3.0 | — | — | WBS‑023.01 |
| WBS‑023.03 | WS09/⁠R1 | Planned | Implement experiment isolation and emergency stop | 25‑Jan‑27 | 25‑Jan‑27 | — | — | 3.0 | — | — | WBS‑023.02 |
| **WBS‑025** | **WS02/⁠R1⁠+⁠R3** | **Planned** | **Trusted release verification and emergency suspension** | **25‑Jan‑27** | **09‑Mar‑27** | **—** | **—** | **19.0** | **—** | **—** | **—** |
| WBS‑025.01 | WS02/⁠R1 | Planned | Implement SBOM scanning signing and provenance | 25‑Jan‑27 | 25‑Jan‑27 | — | — | 4.0 | — | — | WBS‑023.03 |
| WBS‑025.02 | WS02/⁠R1 | Planned | Separate build publish release and deployment permissions | 25‑Jan‑27 | 26‑Jan‑27 | — | — | 4.0 | — | — | WBS‑025.01 |
| WBS‑025.03 | WS02/⁠R1 | Planned | Implement independent artifact verification and protected release | 26‑Jan‑27 | 26‑Jan‑27 | — | — | 4.0 | — | — | WBS‑025.02 |
| WBS‑025.04 | WS02/⁠R3 | Planned | Implement emergency pipeline suspension and trusted restoration | 08‑Mar‑27 | 08‑Mar‑27 | — | — | 4.0 | — | — | WBS‑024.05 |
| WBS‑025.05 | WS02/⁠R3 | Planned | Validate rollback and credential boundaries | 08‑Mar‑27 | 09‑Mar‑27 | — | — | 3.0 | — | — | WBS‑025.04 |
| **WBS‑027** | **WS09/⁠R1** | **Planned** | **Operational and cyber scenario harnesses** | **26‑Jan‑27** | **28‑Jan‑27** | **—** | **—** | **18.0** | **—** | **—** | **—** |
| WBS‑027.01 | WS09/⁠R1 | Planned | Implement operational scenario harnesses RS01–08 (reusable harness; enable scenarios as capabilities arrive) | 26‑Jan‑27 | 27‑Jan‑27 | — | — | 5.0 | — | — | WBS‑025.03 |
| WBS‑027.02 | WS09/⁠R1 | Planned | Implement cyber scenario harnesses CYB01–11 (reusable harness; enable scenarios as capabilities arrive) | 27‑Jan‑27 | 27‑Jan‑27 | — | — | 6.0 | — | — | WBS‑027.01 |
| WBS‑027.03 | WS09/⁠R1 | Planned | Implement timing evidence and reconciliation capture (reusable harness; enable scenarios as capabilities arrive) | 27‑Jan‑27 | 27‑Jan‑27 | — | — | 4.0 | — | — | WBS‑027.02 |
| WBS‑027.04 | WS09/⁠R1 | Planned | Validate scenario reset and safety controls (reusable harness; enable scenarios as capabilities arrive) | 27‑Jan‑27 | 28‑Jan‑27 | — | — | 3.0 | — | — | WBS‑027.03 |
| **WBS‑028** | **WS10/⁠R1** | **Planned** | **Incremental integration and engineering validation** | **28‑Jan‑27** | **29‑Jan‑27** | **—** | **—** | **12.0** | **—** | **—** | **—** |
| WBS‑028.01 | WS10/⁠R1 | Planned | Run incremental contract and component integration | 28‑Jan‑27 | 28‑Jan‑27 | — | — | 4.0 | — | — | WBS‑027.04 |
| WBS‑028.02 | WS10/⁠R1 | Planned | Validate cross-service financial and security invariants | 28‑Jan‑27 | 28‑Jan‑27 | — | — | 4.0 | — | — | WBS‑028.01 |
| WBS‑028.03 | WS10/⁠R1 | Planned | Resolve integration defects and confirm SIT readiness | 28‑Jan‑27 | 29‑Jan‑27 | — | — | 4.0 | — | — | WBS‑028.02 |
| **WBS‑029** | **WS10/⁠R1⁠+⁠R2⁠+⁠R3** | **Planned** | **Formal operational scenarios and evidence** | **29‑Jan‑27** | **12‑Mar‑27** | **—** | **—** | **34.5** | **—** | **—** | **—** |
| WBS‑029.01 | WS10/⁠R1 | Planned | Execute RS01 three times and retain recovery evidence | 29‑Jan‑27 | 29‑Jan‑27 | — | — | 3.0 | — | — | WBS‑028.03 |
| WBS‑029.02 | WS10/⁠R1 | Planned | Execute RS02 three times and retain recovery evidence | 29‑Jan‑27 | 29‑Jan‑27 | — | — | 3.0 | — | — | WBS‑029.01 |
| WBS‑029.04 | WS10/⁠R1 | Planned | Execute RS04 three times and retain recovery evidence | 29‑Jan‑27 | 29‑Jan‑27 | — | — | 3.0 | — | — | WBS‑029.02 |
| WBS‑029.05 | WS10/⁠R1 | Planned | Execute RS05 three times and retain recovery evidence | 01‑Feb‑27 | 01‑Feb‑27 | — | — | 3.0 | — | — | WBS‑029.04 |
| WBS‑029.08 | WS10/⁠R1 | Planned | Execute RS08 three times and retain recovery evidence | 01‑Feb‑27 | 01‑Feb‑27 | — | — | 3.0 | — | — | WBS‑029.05 |
| WBS‑029.03‑R2 | WS10/⁠R2 | Planned | Execute RS03 three times and retain recovery evidence | 17‑Feb‑27 | 17‑Feb‑27 | — | — | 3.0 | — | — | WBS‑022.01 |
| WBS‑029.06‑R2 | WS10/⁠R2 | Planned | Execute RS06 three times and retain recovery evidence | 17‑Feb‑27 | 17‑Feb‑27 | — | — | 3.0 | — | — | WBS‑029.03‑R2 |
| WBS‑029.01‑R3 | WS10/⁠R3 | Planned | Execute RS01 three times and retain recovery evidence — automated cumulative rerun (three executions) | 11‑Mar‑27 | 11‑Mar‑27 | — | — | 1.5 | — | — | WBS‑026.04 |
| WBS‑029.02‑R3 | WS10/⁠R3 | Planned | Execute RS02 three times and retain recovery evidence — automated cumulative rerun (three executions) | 11‑Mar‑27 | 11‑Mar‑27 | — | — | 1.5 | — | — | WBS‑029.01‑R3 |
| WBS‑029.03‑R3 | WS10/⁠R3 | Planned | Execute RS03 three times and retain recovery evidence — automated cumulative rerun (three executions) | 11‑Mar‑27 | 11‑Mar‑27 | — | — | 1.5 | — | — | WBS‑029.02‑R3 |
| WBS‑029.04‑R3 | WS10/⁠R3 | Planned | Execute RS04 three times and retain recovery evidence — automated cumulative rerun (three executions) | 11‑Mar‑27 | 11‑Mar‑27 | — | — | 1.5 | — | — | WBS‑029.03‑R3 |
| WBS‑029.05‑R3 | WS10/⁠R3 | Planned | Execute RS05 three times and retain recovery evidence — automated cumulative rerun (three executions) | 11‑Mar‑27 | 11‑Mar‑27 | — | — | 1.5 | — | — | WBS‑029.04‑R3 |
| WBS‑029.06‑R3 | WS10/⁠R3 | Planned | Execute RS06 three times and retain recovery evidence — automated cumulative rerun (three executions) | 11‑Mar‑27 | 12‑Mar‑27 | — | — | 1.5 | — | — | WBS‑029.05‑R3 |
| WBS‑029.07‑R3 | WS10/⁠R3 | Planned | Execute RS07 three times and retain recovery evidence | 12‑Mar‑27 | 12‑Mar‑27 | — | — | 3.0 | — | — | WBS‑029.06‑R3 |
| WBS‑029.08‑R3 | WS10/⁠R3 | Planned | Execute RS08 three times and retain recovery evidence — automated cumulative rerun (three executions) | 12‑Mar‑27 | 12‑Mar‑27 | — | — | 1.5 | — | — | WBS‑029.07‑R3 |
| **WBS‑030** | **WS10/⁠R1⁠+⁠R2⁠+⁠R3** | **Planned** | **Formal cyber scenarios and evidence** | **01‑Feb‑27** | **17‑Mar‑27** | **—** | **—** | **61.5** | **—** | **—** | **—** |
| WBS‑030.01 | WS10/⁠R1 | Planned | Execute CYB-01 three times and retain security evidence | 01‑Feb‑27 | 01‑Feb‑27 | — | — | 4.0 | — | — | WBS‑029.08 |
| WBS‑030.02 | WS10/⁠R1 | Planned | Execute CYB-02 three times and retain security evidence | 01‑Feb‑27 | 02‑Feb‑27 | — | — | 4.0 | — | — | WBS‑030.01 |
| WBS‑030.03 | WS10/⁠R1 | Planned | Execute CYB-03 three times and retain security evidence | 02‑Feb‑27 | 02‑Feb‑27 | — | — | 4.0 | — | — | WBS‑030.02 |
| WBS‑030.04 | WS10/⁠R1 | Planned | Execute CYB-04 three times and retain security evidence | 02‑Feb‑27 | 02‑Feb‑27 | — | — | 4.0 | — | — | WBS‑030.03 |
| WBS‑030.05 | WS10/⁠R1 | Planned | Execute CYB-05 three times and retain security evidence | 02‑Feb‑27 | 03‑Feb‑27 | — | — | 4.0 | — | — | WBS‑030.04 |
| WBS‑030.06 | WS10/⁠R1 | Planned | Execute CYB-06 three times and retain security evidence | 03‑Feb‑27 | 03‑Feb‑27 | — | — | 4.0 | — | — | WBS‑030.05 |
| WBS‑030.07 | WS10/⁠R1 | Planned | Execute CYB-07 three times and retain security evidence | 03‑Feb‑27 | 03‑Feb‑27 | — | — | 4.0 | — | — | WBS‑030.06 |
| WBS‑030.08 | WS10/⁠R1 | Planned | Execute CYB-08 three times and retain security evidence | 03‑Feb‑27 | 04‑Feb‑27 | — | — | 4.0 | — | — | WBS‑030.07 |
| WBS‑030.09 | WS10/⁠R1 | Planned | Execute CYB-09 three times and retain security evidence | 04‑Feb‑27 | 04‑Feb‑27 | — | — | 4.0 | — | — | WBS‑030.08 |
| WBS‑030.07‑R2 | WS10/⁠R2 | Planned | Execute CYB-07 three times and retain security evidence | 17‑Feb‑27 | 18‑Feb‑27 | — | — | 4.0 | — | — | WBS‑029.06‑R2 |
| WBS‑030.01‑R3 | WS10/⁠R3 | Planned | Execute CYB-01 three times and retain security evidence — automated cumulative rerun (three executions) | 12‑Mar‑27 | 12‑Mar‑27 | — | — | 1.5 | — | — | WBS‑029.08‑R3 |
| WBS‑030.02‑R3 | WS10/⁠R3 | Planned | Execute CYB-02 three times and retain security evidence — automated cumulative rerun (three executions) | 12‑Mar‑27 | 15‑Mar‑27 | — | — | 1.5 | — | — | WBS‑030.01‑R3 |
| WBS‑030.03‑R3 | WS10/⁠R3 | Planned | Execute CYB-03 three times and retain security evidence — automated cumulative rerun (three executions) | 15‑Mar‑27 | 15‑Mar‑27 | — | — | 1.5 | — | — | WBS‑030.02‑R3 |
| WBS‑030.04‑R3 | WS10/⁠R3 | Planned | Execute CYB-04 three times and retain security evidence — automated cumulative rerun (three executions) | 15‑Mar‑27 | 15‑Mar‑27 | — | — | 1.5 | — | — | WBS‑030.03‑R3 |
| WBS‑030.05‑R3 | WS10/⁠R3 | Planned | Execute CYB-05 three times and retain security evidence — automated cumulative rerun (three executions) | 15‑Mar‑27 | 15‑Mar‑27 | — | — | 1.5 | — | — | WBS‑030.04‑R3 |
| WBS‑030.06‑R3 | WS10/⁠R3 | Planned | Execute CYB-06 three times and retain security evidence — automated cumulative rerun (three executions) | 15‑Mar‑27 | 15‑Mar‑27 | — | — | 1.5 | — | — | WBS‑030.05‑R3 |
| WBS‑030.07‑R3 | WS10/⁠R3 | Planned | Execute CYB-07 three times and retain security evidence — automated cumulative rerun (three executions) | 15‑Mar‑27 | 15‑Mar‑27 | — | — | 1.5 | — | — | WBS‑030.06‑R3 |
| WBS‑030.08‑R3 | WS10/⁠R3 | Planned | Execute CYB-08 three times and retain security evidence — automated cumulative rerun (three executions) | 16‑Mar‑27 | 16‑Mar‑27 | — | — | 1.5 | — | — | WBS‑030.07‑R3 |
| WBS‑030.09‑R3 | WS10/⁠R3 | Planned | Execute CYB-09 three times and retain security evidence — automated cumulative rerun (three executions) | 16‑Mar‑27 | 16‑Mar‑27 | — | — | 1.5 | — | — | WBS‑030.08‑R3 |
| WBS‑030.10‑R3 | WS10/⁠R3 | Planned | Execute CYB-10 three times and retain security evidence | 16‑Mar‑27 | 16‑Mar‑27 | — | — | 4.0 | — | — | WBS‑030.09‑R3 |
| WBS‑030.11‑R3 | WS10/⁠R3 | Planned | Execute CYB-11 three times and retain security evidence | 16‑Mar‑27 | 17‑Mar‑27 | — | — | 4.0 | — | — | WBS‑030.10‑R3 |
| **WBS‑031** | **WS10/⁠R1⁠+⁠R2⁠+⁠R3** | **Planned** | **Performance security assessments and regression** | **04‑Feb‑27** | **18‑Mar‑27** | **—** | **—** | **41.0** | **—** | **—** | **—** |
| WBS‑031.01 | WS10/⁠R1 | Planned | Run workload suite and assess latency resource and SLO targets | 04‑Feb‑27 | 05‑Feb‑27 | — | — | 5.0 | — | — | WBS‑030.09 |
| WBS‑031.02 | WS10/⁠R1 | Planned | Run SAST SCA image secrets and configuration assessments | 05‑Feb‑27 | 05‑Feb‑27 | — | — | 4.0 | — | — | WBS‑031.01 |
| WBS‑031.03 | WS10/⁠R1 | Planned | Run DAST and penetration assessment | 05‑Feb‑27 | 05‑Feb‑27 | — | — | 5.0 | — | — | WBS‑031.02 |
| WBS‑031.04 | WS10/⁠R1 | Planned | Run critical journey regression and resolve findings | 05‑Feb‑27 | 08‑Feb‑27 | — | — | 5.0 | — | — | WBS‑031.03 |
| WBS‑031.01‑R2 | WS10/⁠R2 | Planned | Run workload suite and assess latency resource and SLO targets — incremental scope and cumulative regression | 18‑Feb‑27 | 18‑Feb‑27 | — | — | 3.0 | — | — | WBS‑030.07‑R2 |
| WBS‑031.02‑R2 | WS10/⁠R2 | Planned | Run SAST SCA image secrets and configuration assessments — incremental scope and cumulative regression | 18‑Feb‑27 | 18‑Feb‑27 | — | — | 2.0 | — | — | WBS‑031.01‑R2 |
| WBS‑031.03‑R2 | WS10/⁠R2 | Planned | Run DAST and penetration assessment — incremental scope and cumulative regression | 19‑Feb‑27 | 19‑Feb‑27 | — | — | 3.0 | — | — | WBS‑031.02‑R2 |
| WBS‑031.04‑R2 | WS10/⁠R2 | Planned | Run critical journey regression and resolve findings — incremental scope and cumulative regression | 19‑Feb‑27 | 19‑Feb‑27 | — | — | 3.0 | — | — | WBS‑031.03‑R2 |
| WBS‑031.01‑R3 | WS10/⁠R3 | Planned | Run workload suite and assess latency resource and SLO targets — incremental scope and cumulative regression | 17‑Mar‑27 | 17‑Mar‑27 | — | — | 3.0 | — | — | WBS‑030.11‑R3 |
| WBS‑031.02‑R3 | WS10/⁠R3 | Planned | Run SAST SCA image secrets and configuration assessments — incremental scope and cumulative regression | 17‑Mar‑27 | 17‑Mar‑27 | — | — | 2.0 | — | — | WBS‑031.01‑R3 |
| WBS‑031.03‑R3 | WS10/⁠R3 | Planned | Run DAST and penetration assessment — incremental scope and cumulative regression | 18‑Mar‑27 | 18‑Mar‑27 | — | — | 3.0 | — | — | WBS‑031.02‑R3 |
| WBS‑031.04‑R3 | WS10/⁠R3 | Planned | Run critical journey regression and resolve findings — incremental scope and cumulative regression | 18‑Mar‑27 | 18‑Mar‑27 | — | — | 3.0 | — | — | WBS‑031.03‑R3 |
| WBS‑032.01 | WS10/⁠R1 | Planned | Conduct business UAT and financial reconciliation | 08‑Feb‑27 | 08‑Feb‑27 | — | — | 4.0 | — | — | WBS‑031.04 |
| WBS‑032.02 | WS10/⁠R1 | Planned | Conduct SRE OAT and recovery review | 08‑Feb‑27 | 08‑Feb‑27 | — | — | 4.0 | — | — | WBS‑032.01 |
| WBS‑032.03 | WS10/⁠R1 | Planned | Remediate and retest mandatory failures | 09‑Feb‑27 | 09‑Feb‑27 | — | — | 6.0 | — | — | WBS‑032.02 |
| WBS‑032.04 | WS10/⁠R1 | Planned | Review G3 evidence and operational handbook | 09‑Feb‑27 | 09‑Feb‑27 | — | — | 3.0 | — | — | WBS‑032.03 |
| R1‑DOC‑138 | WS10/⁠R1 | Planned | SIT completion report and sign-off | 09‑Feb‑27 | 09‑Feb‑27 | — | — | 1.0 | — | — | WBS‑032.04 |
| R1‑DOC‑139 | WS10/⁠R1 | Planned | Performance and capacity report and sign-off | 09‑Feb‑27 | 09‑Feb‑27 | — | — | 1.0 | — | — | R1‑DOC‑138 |
| R1‑DOC‑140 | WS10/⁠R1 | Planned | Resilience and cyber test completion sign-off | 09‑Feb‑27 | 10‑Feb‑27 | — | — | 1.0 | — | — | R1‑DOC‑139 |
| R1‑DOC‑141 | WS10/⁠R1 | Planned | UAT OAT financial reconciliation and regression sign-offs | 10‑Feb‑27 | 10‑Feb‑27 | — | — | 1.0 | — | — | R1‑DOC‑140 |
| R1‑DOC‑142 | WS10/⁠R1 | Planned | Requirements architecture traceability and release evidence sign-off | 10‑Feb‑27 | 10‑Feb‑27 | — | — | 1.0 | — | — | R1‑DOC‑141 |
| **WBS‑033** | **WS11/⁠R1⁠+⁠R2⁠+⁠R3** | **Planned** | **Operational transition, preproduction rehearsal and readiness** | **10‑Feb‑27** | **24‑Mar‑27** | **—** | **—** | **30.0** | **—** | **—** | **—** |
| WBS‑033.01 | WS11/⁠R1 | Planned | Prepare isolated Pre-Production and immutable release | 10‑Feb‑27 | 10‑Feb‑27 | — | — | 2.0 | — | — | R1‑DOC‑142 |
| WBS‑033.02 | WS11/⁠R1 | Planned | Rehearse deployment and schema migration | 10‑Feb‑27 | 10‑Feb‑27 | — | — | 2.0 | — | — | WBS‑033.01 |
| WBS‑033.03 | WS11/⁠R1 | Planned | Rehearse rollback and recovery | 10‑Feb‑27 | 10‑Feb‑27 | — | — | 2.0 | — | — | WBS‑033.02 |
| WBS‑033.04 | WS11/⁠R1 | Planned | Complete security clearance and regression | 10‑Feb‑27 | 10‑Feb‑27 | — | — | 2.0 | — | — | WBS‑033.03 |
| WBS‑033.05 | WS11/⁠R1 | Planned | Complete KT reverse KT and readiness review | 10‑Feb‑27 | 11‑Feb‑27 | — | — | 2.0 | — | — | WBS‑033.04 |
| WBS‑033.01‑R2 | WS11/⁠R2 | Planned | Prepare isolated Pre-Production and immutable release | 23‑Feb‑27 | 24‑Feb‑27 | — | — | 2.0 | — | — | R2‑DOC‑257 |
| WBS‑033.02‑R2 | WS11/⁠R2 | Planned | Rehearse deployment and schema migration | 24‑Feb‑27 | 24‑Feb‑27 | — | — | 2.0 | — | — | WBS‑033.01‑R2 |
| WBS‑033.03‑R2 | WS11/⁠R2 | Planned | Rehearse rollback and recovery | 24‑Feb‑27 | 24‑Feb‑27 | — | — | 2.0 | — | — | WBS‑033.02‑R2 |
| WBS‑033.04‑R2 | WS11/⁠R2 | Planned | Complete security clearance and regression | 24‑Feb‑27 | 24‑Feb‑27 | — | — | 2.0 | — | — | WBS‑033.03‑R2 |
| WBS‑033.05‑R2 | WS11/⁠R2 | Planned | Complete KT reverse KT and readiness review | 24‑Feb‑27 | 25‑Feb‑27 | — | — | 2.0 | — | — | WBS‑033.04‑R2 |
| WBS‑033.01‑R3 | WS11/⁠R3 | Planned | Prepare isolated Pre-Production and immutable release | 22‑Mar‑27 | 23‑Mar‑27 | — | — | 2.0 | — | — | R3‑DOC‑372 |
| WBS‑033.02‑R3 | WS11/⁠R3 | Planned | Rehearse deployment and schema migration | 23‑Mar‑27 | 23‑Mar‑27 | — | — | 2.0 | — | — | WBS‑033.01‑R3 |
| WBS‑033.03‑R3 | WS11/⁠R3 | Planned | Rehearse rollback and recovery | 23‑Mar‑27 | 23‑Mar‑27 | — | — | 2.0 | — | — | WBS‑033.02‑R3 |
| WBS‑033.04‑R3 | WS11/⁠R3 | Planned | Complete security clearance and regression | 23‑Mar‑27 | 23‑Mar‑27 | — | — | 2.0 | — | — | WBS‑033.03‑R3 |
| WBS‑033.05‑R3 | WS11/⁠R3 | Planned | Complete KT reverse KT and readiness review | 23‑Mar‑27 | 24‑Mar‑27 | — | — | 2.0 | — | — | WBS‑033.04‑R3 |
| R1‑KT‑SIGN | WS11/⁠R1 | Planned | Operational transition and handover; formal KT and reverse KT sign-off; residual risks and readiness acceptance | 25‑Feb‑27 | 25‑Feb‑27 | — | — | 3.0 | — | — | WBS‑033.05 |
| R1‑G3 | R1 | Planned | G3 — Production authorization (all mandatory sign-offs accepted) | 26‑Feb‑27 | 26‑Feb‑27 | — | — | 1.0 | — | — | R1‑DOC‑138; R1‑DOC‑139; R1‑DOC‑140; R1‑DOC‑141; R1‑DOC‑142; R1‑KT‑SIGN; WBS‑033.04; WBS‑033.05; LIFE‑M1; WBS‑004.03 |
| **WBS‑034** | **WS11/⁠R1⁠+⁠R2⁠+⁠R3** | **Planned** | **Production deployment reconciliation and cleanup** | **26‑Feb‑27** | **29‑Apr‑27** | **—** | **—** | **16.5** | **—** | **—** | **—** |
| WBS‑034.01 | WS11/⁠R1 | Planned | Deploy authorized production release | 26‑Feb‑27 | 26‑Feb‑27 | — | — | 3.0 | — | — | R1‑G3 |
| WBS‑034.02 | WS11/⁠R1 | Planned | Validate infrastructure/application/database health, synthetic customer journeys and financial reconciliation | 26‑Feb‑27 | 26‑Feb‑27 | — | — | 1.0 | — | — | WBS‑034.01 |
| WBS‑034.03 | WS11/⁠R1 | Planned | Verify production recovery, observability, alerting and security controls | 26‑Feb‑27 | 26‑Feb‑27 | — | — | 1.0 | — | — | WBS‑034.02 |
| WBS‑034.04 | WS11/⁠R1 | Planned | Remove simulation tooling and temporary privileges | 26‑Feb‑27 | 26‑Feb‑27 | — | — | 0.5 | — | — | WBS‑034.03 |
| WBS‑034.01‑R2 | WS11/⁠R2 | Planned | Deploy authorized production release | 31‑Mar‑27 | 31‑Mar‑27 | — | — | 3.0 | — | — | R2‑G3 |
| WBS‑034.02‑R2 | WS11/⁠R2 | Planned | Validate infrastructure/application/database health, synthetic customer journeys and financial reconciliation | 31‑Mar‑27 | 31‑Mar‑27 | — | — | 1.0 | — | — | WBS‑034.01‑R2 |
| WBS‑034.03‑R2 | WS11/⁠R2 | Planned | Verify production recovery, observability, alerting and security controls | 31‑Mar‑27 | 31‑Mar‑27 | — | — | 1.0 | — | — | WBS‑034.02‑R2 |
| WBS‑034.04‑R2 | WS11/⁠R2 | Planned | Remove simulation tooling and temporary privileges | 31‑Mar‑27 | 31‑Mar‑27 | — | — | 0.5 | — | — | WBS‑034.03‑R2 |
| WBS‑034.01‑R3 | WS11/⁠R3 | Planned | Deploy authorized production release | 29‑Apr‑27 | 29‑Apr‑27 | — | — | 3.0 | — | — | R3‑G3 |
| WBS‑034.02‑R3 | WS11/⁠R3 | Planned | Validate infrastructure/application/database health, synthetic customer journeys and financial reconciliation | 29‑Apr‑27 | 29‑Apr‑27 | — | — | 1.0 | — | — | WBS‑034.01‑R3 |
| WBS‑034.03‑R3 | WS11/⁠R3 | Planned | Verify production recovery, observability, alerting and security controls | 29‑Apr‑27 | 29‑Apr‑27 | — | — | 1.0 | — | — | WBS‑034.02‑R3 |
| WBS‑034.04‑R3 | WS11/⁠R3 | Planned | Remove simulation tooling and temporary privileges | 29‑Apr‑27 | 29‑Apr‑27 | — | — | 0.5 | — | — | WBS‑034.03‑R3 |
| **WBS‑035** | **WS11/⁠R1⁠+⁠R2⁠+⁠R3** | **Planned** | **Post-cleanup validation and release exit sign-off** | **26‑Feb‑27** | **29‑Apr‑27** | **—** | **—** | **6.0** | **—** | **—** | **—** |
| WBS‑035.01 | WS11/⁠R1 | Planned | Run post-cleanup regression and reconcile | 26‑Feb‑27 | 26‑Feb‑27 | — | — | 1.0 | — | — | WBS‑034.04 |
| WBS‑035.02 | WS11/⁠R1 | Planned | Formal production validation sign-off and release exit | 26‑Feb‑27 | 26‑Feb‑27 | — | — | 1.0 | — | — | WBS‑035.01 |
| WBS‑035.01‑R2 | WS11/⁠R2 | Planned | Run post-cleanup regression and reconcile | 31‑Mar‑27 | 31‑Mar‑27 | — | — | 1.0 | — | — | WBS‑034.04‑R2 |
| WBS‑035.02‑R2 | WS11/⁠R2 | Planned | Formal production validation sign-off and release exit | 31‑Mar‑27 | 31‑Mar‑27 | — | — | 1.0 | — | — | WBS‑035.01‑R2 |
| WBS‑035.01‑R3 | WS11/⁠R3 | Planned | Run post-cleanup regression and reconcile | 29‑Apr‑27 | 29‑Apr‑27 | — | — | 1.0 | — | — | WBS‑034.04‑R3 |
| WBS‑035.02‑R3 | WS11/⁠R3 | Planned | Formal production validation sign-off and release exit | 29‑Apr‑27 | 29‑Apr‑27 | — | — | 1.0 | — | — | WBS‑035.01‑R3 |
| **WBS‑011** | **WS03/⁠R2** | **Planned** | **Wire acceptance settlement and external adapters** | **11‑Feb‑27** | **12‑Feb‑27** | **—** | **—** | **19.0** | **—** | **—** | **—** |
| WBS‑011.01 | WS03/⁠R2 | Planned | Implement Wire validation screening and reservation | 11‑Feb‑27 | 11‑Feb‑27 | — | — | 4.0 | — | — | WBS‑033.05 |
| WBS‑011.02 | WS03/⁠R2 | Planned | Implement durable bank acknowledgement and async submission | 11‑Feb‑27 | 11‑Feb‑27 | — | — | 4.0 | — | — | WBS‑011.01 |
| WBS‑011.03 | WS03/⁠R2 | Planned | Implement synthetic SWIFT windows and network adapter | 11‑Feb‑27 | 12‑Feb‑27 | — | — | 4.0 | — | — | WBS‑011.02 |
| WBS‑011.04 | WS03/⁠R2 | Planned | Implement settlement accounting and confirmed failure handling | 12‑Feb‑27 | 12‑Feb‑27 | — | — | 4.0 | — | — | WBS‑011.03 |
| WBS‑011.05 | WS03/⁠R2 | Planned | Test Wire lifecycle and unknown outcomes | 12‑Feb‑27 | 12‑Feb‑27 | — | — | 3.0 | — | — | WBS‑011.04 |
| WBS‑032.01‑R2 | WS10/⁠R2 | Planned | Conduct business UAT and financial reconciliation — incremental scope and cumulative regression | 19‑Feb‑27 | 22‑Feb‑27 | — | — | 3.0 | — | — | WBS‑031.04‑R2 |
| WBS‑032.02‑R2 | WS10/⁠R2 | Planned | Conduct SRE OAT and recovery review — incremental scope and cumulative regression | 22‑Feb‑27 | 22‑Feb‑27 | — | — | 3.0 | — | — | WBS‑032.01‑R2 |
| WBS‑032.03‑R2 | WS10/⁠R2 | Planned | Remediate and retest mandatory failures — incremental scope and cumulative regression | 22‑Feb‑27 | 22‑Feb‑27 | — | — | 4.0 | — | — | WBS‑032.02‑R2 |
| WBS‑032.04‑R2 | WS10/⁠R2 | Planned | Review G3 evidence and operational handbook — incremental scope and cumulative regression | 23‑Feb‑27 | 23‑Feb‑27 | — | — | 2.0 | — | — | WBS‑032.03‑R2 |
| R2‑DOC‑253 | WS10/⁠R2 | Planned | SIT completion report and sign-off | 23‑Feb‑27 | 23‑Feb‑27 | — | — | 1.0 | — | — | WBS‑032.04‑R2 |
| R2‑DOC‑254 | WS10/⁠R2 | Planned | Performance and capacity report and sign-off | 23‑Feb‑27 | 23‑Feb‑27 | — | — | 1.0 | — | — | R2‑DOC‑253 |
| R2‑DOC‑255 | WS10/⁠R2 | Planned | Resilience and cyber test completion sign-off | 23‑Feb‑27 | 23‑Feb‑27 | — | — | 1.0 | — | — | R2‑DOC‑254 |
| R2‑DOC‑256 | WS10/⁠R2 | Planned | UAT OAT financial reconciliation and regression sign-offs | 23‑Feb‑27 | 23‑Feb‑27 | — | — | 1.0 | — | — | R2‑DOC‑255 |
| R2‑DOC‑257 | WS10/⁠R2 | Planned | Requirements architecture traceability and release evidence sign-off | 23‑Feb‑27 | 23‑Feb‑27 | — | — | 1.0 | — | — | R2‑DOC‑256 |
| R2‑KT‑SIGN | WS11/⁠R2 | Planned | Operational transition and handover; formal KT and reverse KT sign-off; residual risks and readiness acceptance | 30‑Mar‑27 | 30‑Mar‑27 | — | — | 3.0 | — | — | WBS‑033.05‑R2 |
| R2‑G3 | R2 | Planned | G3 — Production authorization (all mandatory sign-offs accepted) | 31‑Mar‑27 | 31‑Mar‑27 | — | — | 1.0 | — | — | R2‑DOC‑253; R2‑DOC‑254; R2‑DOC‑255; R2‑DOC‑256; R2‑DOC‑257; R2‑KT‑SIGN; WBS‑033.04‑R2; WBS‑033.05‑R2; WBS‑035.02 |
| **WBS‑020** | **WS07/⁠R3** | **Planned** | **Regional failover fencing and readiness** | **25‑Feb‑27** | **02‑Mar‑27** | **—** | **—** | **19.0** | **—** | **—** | **—** |
| WBS‑020.01 | WS07/⁠R3 | Planned | Implement regional health and replication readiness | 25‑Feb‑27 | 25‑Feb‑27 | — | — | 4.0 | — | — | WBS‑033.05‑R2 |
| WBS‑020.02 | WS07/⁠R3 | Planned | Implement fencing promotion and traffic steering | 01‑Mar‑27 | 01‑Mar‑27 | — | — | 4.0 | — | — | WBS‑020.01 |
| WBS‑020.03 | WS07/⁠R3 | Planned | Implement manual and automatic failover authorization | 01‑Mar‑27 | 01‑Mar‑27 | — | — | 4.0 | — | — | WBS‑020.02 |
| WBS‑020.04 | WS07/⁠R3 | Planned | Implement resync and controlled failback | 02‑Mar‑27 | 02‑Mar‑27 | — | — | 4.0 | — | — | WBS‑020.03 |
| WBS‑020.05 | WS07/⁠R3 | Planned | Test unsafe and unknown readiness blocking | 02‑Mar‑27 | 02‑Mar‑27 | — | — | 3.0 | — | — | WBS‑020.04 |
| **WBS‑024** | **WS07/⁠R3** | **Planned** | **Cyber recovery assurance and protected restoration** | **03‑Mar‑27** | **08‑Mar‑27** | **—** | **—** | **20.0** | **—** | **—** | **—** |
| WBS‑024.01 | WS07/⁠R3 | Planned | Implement protected backup and isolated restore | 03‑Mar‑27 | 04‑Mar‑27 | — | — | 4.0 | — | — | WBS‑022.04 |
| WBS‑024.02 | WS07/⁠R3 | Planned | Implement trusted evidence reconstruction and reconciliation | 04‑Mar‑27 | 04‑Mar‑27 | — | — | 4.0 | — | — | WBS‑024.01 |
| WBS‑024.03 | WS07/⁠R3 | Planned | Implement four-dimension recovery assurance | 04‑Mar‑27 | 05‑Mar‑27 | — | — | 4.0 | — | — | WBS‑024.02 |
| WBS‑024.04 | WS07/⁠R3 | Planned | Implement independent cyber clearance and recovery blocking | 05‑Mar‑27 | 05‑Mar‑27 | — | — | 4.0 | — | — | WBS‑024.03 |
| WBS‑024.05 | WS07/⁠R3 | Planned | Validate trusted restoration and unknown outcomes | 05‑Mar‑27 | 08‑Mar‑27 | — | — | 4.0 | — | — | WBS‑024.04 |
| **WBS‑026** | **WS08/⁠R3** | **Planned** | **Security posture and business recovery visibility** | **09‑Mar‑27** | **10‑Mar‑27** | **—** | **—** | **15.0** | **—** | **—** | **—** |
| WBS‑026.01 | WS08/⁠R3 | Planned | Build security posture and incident drilldown | 09‑Mar‑27 | 09‑Mar‑27 | — | — | 4.0 | — | — | WBS‑025.05 |
| WBS‑026.02 | WS08/⁠R3 | Planned | Build business recovery and financial impact views | 09‑Mar‑27 | 10‑Mar‑27 | — | — | 4.0 | — | — | WBS‑026.01 |
| WBS‑026.03 | WS08/⁠R3 | Planned | Implement continuous assurance inventory and control status | 10‑Mar‑27 | 10‑Mar‑27 | — | — | 4.0 | — | — | WBS‑026.02 |
| WBS‑026.04 | WS08/⁠R3 | Planned | Validate independent status and stale behavior | 10‑Mar‑27 | 10‑Mar‑27 | — | — | 3.0 | — | — | WBS‑026.03 |
| WBS‑032.01‑R3 | WS10/⁠R3 | Planned | Conduct business UAT and financial reconciliation — incremental scope and cumulative regression | 18‑Mar‑27 | 19‑Mar‑27 | — | — | 3.0 | — | — | WBS‑031.04‑R3 |
| WBS‑032.02‑R3 | WS10/⁠R3 | Planned | Conduct SRE OAT and recovery review — incremental scope and cumulative regression | 19‑Mar‑27 | 19‑Mar‑27 | — | — | 3.0 | — | — | WBS‑032.01‑R3 |
| WBS‑032.03‑R3 | WS10/⁠R3 | Planned | Remediate and retest mandatory failures — incremental scope and cumulative regression | 19‑Mar‑27 | 19‑Mar‑27 | — | — | 4.0 | — | — | WBS‑032.02‑R3 |
| WBS‑032.04‑R3 | WS10/⁠R3 | Planned | Review G3 evidence and operational handbook — incremental scope and cumulative regression | 22‑Mar‑27 | 22‑Mar‑27 | — | — | 2.0 | — | — | WBS‑032.03‑R3 |
| R3‑DOC‑368 | WS10/⁠R3 | Planned | SIT completion report and sign-off | 22‑Mar‑27 | 22‑Mar‑27 | — | — | 1.0 | — | — | WBS‑032.04‑R3 |
| R3‑DOC‑369 | WS10/⁠R3 | Planned | Performance and capacity report and sign-off | 22‑Mar‑27 | 22‑Mar‑27 | — | — | 1.0 | — | — | R3‑DOC‑368 |
| R3‑DOC‑370 | WS10/⁠R3 | Planned | Resilience and cyber test completion sign-off | 22‑Mar‑27 | 22‑Mar‑27 | — | — | 1.0 | — | — | R3‑DOC‑369 |
| R3‑DOC‑371 | WS10/⁠R3 | Planned | UAT OAT financial reconciliation and regression sign-offs | 22‑Mar‑27 | 22‑Mar‑27 | — | — | 1.0 | — | — | R3‑DOC‑370 |
| R3‑DOC‑372 | WS10/⁠R3 | Planned | Requirements architecture traceability and release evidence sign-off | 22‑Mar‑27 | 22‑Mar‑27 | — | — | 1.0 | — | — | R3‑DOC‑371 |
| R3‑KT‑SIGN | WS11/⁠R3 | Planned | Operational transition and handover; formal KT and reverse KT sign-off; residual risks and readiness acceptance | 28‑Apr‑27 | 28‑Apr‑27 | — | — | 3.0 | — | — | WBS‑033.05‑R3 |
| R3‑G3 | R3 | Planned | G3 — Production authorization (all mandatory sign-offs accepted) | 29‑Apr‑27 | 29‑Apr‑27 | — | — | 1.0 | — | — | R3‑DOC‑368; R3‑DOC‑369; R3‑DOC‑370; R3‑DOC‑371; R3‑DOC‑372; R3‑KT‑SIGN; WBS‑033.04‑R3; WBS‑033.05‑R3; WBS‑035.02‑R2 |
| WBS‑037.03 | WS11/⁠R3 | Planned | Consolidated closure: final reconciliation, benefits review, residual risk transfer, lessons learned and evidence archive | 30‑Apr‑27 | 30‑Apr‑27 | — | — | 3.0 | — | — | WBS‑035.02; WBS‑035.02‑R2; WBS‑035.02‑R3 |
| LIFE‑G4 | Program‑wide | Planned | G4 — Consolidated project closure approval | 30‑Apr‑27 | 30‑Apr‑27 | — | — | 1.0 | — | — | WBS‑037.03 |
