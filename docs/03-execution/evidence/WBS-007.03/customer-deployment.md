# Customer Banking Deployment Record

**Activity:** WBS-007.03
**Environment:** Isolated local ARM64 validation
**Publication status:** HOLD

## 1. Deployment topology

```mermaid
flowchart TD
    B[Customer browser] -->|HTTPS| H[HAProxy customer ingress]
    H -->|mTLS| N[NGINX customer frontend]
    H -->|mTLS customer authentication| C[CIAM customer listener]
    H -->|mTLS banking API| G[API Gateway]
    G -->|HTTPS JWKS| C
    G -->|mTLS| L[Account Ledger]
    C -->|Verified TLS| CD[(CIAM database)]
    L -->|mTLS| LD[(Ledger database)]
```

The frontend is static React and TypeScript content hosted
by NGINX. Banking operations remain within the application
and domain services.

Only the customer ingress exposes a host port, restricted
to loopback in the validation environment.

## 2. Resource allocations

| Component | Memory limit | CPU limit |
|---|---:|---:|
| Customer ingress | 32 MiB | 0.25 |
| Customer frontend | 32 MiB | 0.25 |
| CIAM | 96 MiB | 0.50 |
| API Gateway | 64 MiB | 0.50 |
| Account Ledger | 96 MiB | 0.50 |
| CIAM database | 96 MiB | 0.25 |
| Ledger database | 96 MiB | 0.25 |
| Total | 512 MiB | 2.50 |

No existing resource allocations were increased.

## 3. Deployment definitions

| Component | Repository definition |
|---|---|
| Frontend | apps/customer-banking-ui/deployment/Dockerfile |
| Ingress | infra/routing/customer/Dockerfile |
| Ingress routing | infra/routing/customer/haproxy.cfg |
| Customer CIAM | services/ciam/deployment/Dockerfile.customer |
| CIAM startup | services/ciam/application/customer_startup.py |
| CIAM health check | services/ciam/application/customer_healthcheck.py |
| PKI policy | config/pki/issuance-policy.json |

Frontend build:

```bash
cd apps/customer-banking-ui
npm ci
npm run build
docker build --platform linux/arm64 \
    -f deployment/Dockerfile \
    -t resilience/customer-ui:wbs00703-mtls .
```

Customer ingress build from repository root:

```bash
docker build --platform linux/arm64 \
    -f infra/routing/customer/Dockerfile \
    -t resilience/customer-ingress:wbs00703-patched \
    infra/routing/customer
```

The customer CIAM Dockerfile extends the locally validated
CIAM image. Its base tag must resolve to the previously
validated original image identity before building.

The retained Dockerfile and startup modules document the
local candidate construction. They do not constitute an
approved immutable production release or complete automated
deployment pipeline.

## 4. Transport and identity controls

- Customer HTTPS terminates at HAProxy.
- HAProxy authenticates to CIAM and Gateway using a scoped
  client certificate and verifies backend server identities.
- NGINX requires a trusted client certificate and explicitly
  authorizes the designated ingress certificate.
- CIAM customer authentication is restricted to port 8443.
- CIAM internal HTTPS on port 8080 exposes JWKS and health
  endpoints, not customer or workforce authentication.
- Gateway independently validates customer access tokens.
- Ledger independently enforces customer account ownership.
- Ledger database connectivity uses verified TLS and
  client certificate authentication.
- CIAM database connectivity uses verified server TLS.

Temporary scoped certificate authorities and credentials
were used for isolated validation. Their issuance,
distribution and rotation are not an approved permanent
enterprise PKI operating model.

No private keys, credentials or live runtime secret
directories are part of this deployment record.

## 5. Security remediation

The customer frontend image was patched to address its
reported Alpine package vulnerabilities.

The customer ingress image derives from the existing
HAProxy base and upgrades busybox, busybox-binsh and
ssl_client to 1.38.0-r13.

The shared foundation HAProxy image was not modified.

Final assessment reported zero findings across the four
assessed deployed images and npm dependencies. This result
is limited to scanner coverage and assessment time.

Final regression was executed after patching and deployment.

## 6. Recovery and operational limitations

CIAM graceful shutdown, HTTPS health recovery and
post-recovery authenticated customer regression passed.

Previous containers were retained for local rollback.
The coordinated deployment rollback path was not exercised.

Live browser journeys are deferred to WBS-007.05.
Integrated capacity and regional failover are not certified.

Inherited CIAM database and JWKS transport security
concerns remain subject to separate security reconciliation.
No risk acceptance or security exception is granted.

LIFE-M1 and image publication remain HOLD.
