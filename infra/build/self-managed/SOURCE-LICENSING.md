# SEC-004 Third-Party Source Licensing

## Scope

This directory contains engineering build definitions,
remediation patches and supporting qualification materials.

Third-party source portions retain their applicable
upstream licenses and copyright notices. The remediation
patches are modified materials, not official upstream releases.

No container image distribution, publication, deployment
or legal clearance is authorized by this record.

## Upstream components

| Component | Source revision | Upstream license |
|---|---|---|
| Prometheus | 09044a3c117f4690a75518ae0ef591a9c7181939 | Apache-2.0 |
| Loki | 56f8c86a518e652c21f4d13db10e193b729115d8 | AGPL-3.0 |
| Tempo | 91520114b4bf77bb168c53c2e9f02ec4f3462035 | AGPL-3.0 |
| Grafana | fe71560c5b99cec28dd57b2ebd72aae7bdd6212b | AGPL-3.0 |

The Loki dependency patch also contains modifications
to vendored golang.org/x/net source. Applicable upstream
license records are retained separately.

Grafana plugin source revisions are recorded below.
The Tempo migration candidate is a distinct source
revision from the original Tempo datasource checkpoint.

## Grafana plugin source records

- `grafana-azure-monitor-datasource`: `a8f617ccc24a5b1be1bc70a94698181cae999d33`
- `grafana-cloudmonitoring-datasource`: `3750797ba7c623be08a359183c2fb5b2f9d84942`
- `grafana-cloudwatch-datasource`: `f2ab08b22bedc0de998c7273f3f211d762f31ae2`
- `grafana-influxdb-datasource`: `012693c206e196e76c3af5b62d601f6e3b88fdfe`
- `grafana-jaeger-datasource`: `d4341ae98525d97919b2005f014d2123eee1cf47`
- `grafana-loki-datasource`: `1f717058817bc8f1e959135d08980ed31540fc77`
- `grafana-mssql-datasource`: `76021d71db9d8f2b613ae80eb84f72888504fa41`
- `grafana-mysql-datasource`: `86e8be28201b930fd14e188e62da452d2ae1098e`
- `grafana-opentsdb-datasource`: `58cb1ba06a7c0426bedd10bc12a2c5c4a31fd276`
- `grafana-postgresql-datasource`: `d9af7e6f377b2fc002334b6a841d49c45c4b43d2`
- `grafana-prometheus-datasource`: `6448787d9fd564f5b8c7b257185d68b5a16bb846`
- `grafana-pyroscope-datasource`: `bf64afd09e06b8f81b7b39cb602aa4015d2c402e`
- `grafana-tempo-datasource`: `e6c84c7cedd6428655ff365598e7f118255aa443`
- `grafana-zipkin-datasource`: `7b2951fe6b6ca5cb215754542f33aa0550b744a9`

Tempo migration revision:
`a77ebd71c66457362f3da71b8fb08daf5e0b3de5`.

## Distribution status

HOLD.

Source license records do not establish complete
redistribution compliance. Applicable modification
notices, license terms, corresponding source obligations
and third-party material restrictions require review.

Existing image distribution and release restrictions
remain unchanged.
