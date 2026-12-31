# Third-Party Source Modification Inventory

The following records identify SEC-004 modifications
to third-party source materials.

These are independent engineering remediation
materials, not official upstream releases.

Original upstream copyrights and applicable license
conditions remain in effect.

The repository does not assert a replacement license
over third-party materials.

Dates below identify the latest Git commit affecting
each retained patch, not the upstream release date.

## grafana/patches/grafana-restricted-trust.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/pkg/plugins/manager/signature/manifest.go
- b/pkg/plugins/manager/signature/sec004_crypto_test.go
- b/pkg/plugins/manager/signature/sec004_loader_test.go
- b/pkg/plugins/manager/signature/sec004_policy.go
- b/pkg/plugins/manager/signature/sec004_policy.json
- b/pkg/plugins/manager/signature/sec004_policy_test.go
- b/pkg/plugins/manager/signature/signature.go
- b/pkg/plugins/manager/signature/testdata/sec004/cloudwatch.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/grafana-azure-monitor-datasource.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/grafana-postgresql-datasource.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/grafana-pyroscope-datasource.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/influxdb.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/jaeger.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/loki.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/mssql.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/mysql.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/opentsdb.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/prometheus.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/stackdriver.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/tempo.manifest
- b/pkg/plugins/manager/signature/testdata/sec004/zipkin.manifest

## grafana/patches/plugins/grafana-azure-monitor-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Empty patch; no source modification.

## grafana/patches/plugins/grafana-cloudmonitoring-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-cloudwatch-datasource.patch

Applicable upstream license: Apache-2.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-influxdb-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-jaeger-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-loki-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-mssql-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-mysql-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-opentsdb-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-postgresql-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-prometheus-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-pyroscope-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-tempo-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/plugins/grafana-zipkin-datasource.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## grafana/patches/tempo-migration-dependency.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## loki/patches/dependency-remediation.patch

Applicable upstream license: AGPL-3.0; vendored Go source retains BSD-style terms

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum
- b/vendor/golang.org/x/net/http2/server.go
- b/vendor/golang.org/x/net/http2/transport_wrap.go
- b/vendor/golang.org/x/net/idna/idna.go
- b/vendor/golang.org/x/net/idna/punycode.go
- b/vendor/modules.txt

## prometheus/patches/dependency-remediation.patch

Applicable upstream license: Apache-2.0

Latest patch commit date: 2026-12-29

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum

## tempo/patches/dependency-remediation.patch

Applicable upstream license: AGPL-3.0

Latest patch commit date: 2026-12-30

Status: Modified upstream material.

Affected source paths:

- b/go.mod
- b/go.sum
- b/modules/distributor/receiver/shim.go

## Vendored Go source attribution

Copyright 2014, 2016 and 2026 The Go Authors.
All rights reserved.

Applicable BSD-style license and patent records
are retained under loki/licenses/golang-x-net.

## Distribution restrictions

This inventory supplements upstream license records.
It does not replace notices required within modified
source files or establish legal compliance.

Container image distribution, publication and
deployment remain unauthorized.

## Licensing of remediation contributions

To the extent that the repository contributor owns
copyright in the SEC-004 remediation contributions,
those contributions are offered under the applicable
upstream license identified for each patch above.

- Prometheus remediation: Apache License 2.0.
- Loki remediation: GNU AGPL version 3, with applicable
  BSD-style terms retained for vendored Go source.
- Tempo remediation: GNU AGPL version 3.
- Grafana core remediation: GNU AGPL version 3.
- Grafana CloudWatch plugin remediation: Apache License 2.0.
- Other listed Grafana plugin remediation: GNU AGPL version 3.
- Tempo datasource migration remediation: GNU AGPL version 3.

Original third-party copyright, attribution, patent
and licensing terms remain applicable.

This grant does not extend to third-party rights
that the repository contributor does not own.

The modification inventory accompanies the distributed
patch files and identifies affected source paths and
relevant patch commit dates.

Applicable upstream obligations remain in force when
patches are applied and modified source or binaries
are subsequently distributed or made available over
a network.

No container image release, deployment or framework
activation is authorized by this statement.
