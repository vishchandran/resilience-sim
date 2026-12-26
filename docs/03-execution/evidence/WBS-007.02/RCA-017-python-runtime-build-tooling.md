# RCA-017 — Python Runtime Build-Tooling Exposure

## 1. Incident summary

- Activity: WBS-007.02 — Implement balance and history APIs.
- Discovery date: 2026-12-25.
- Classification: Shared build architecture and software supply-chain security.
- Corrective implementation: Accepted by Program Owner.
- Residual security remediation: Open under SEC-004.
- Image publication: HOLD.

Final container security assessment identified vulnerable
build tooling in the initial account-ledger and API gateway
runtime images. Six distinct CVEs were reported in each
image, representing twelve vulnerability instances.

No exploitation, customer-data compromise or financial
loss was established by this assessment.

## 2. Root cause

The initial shared Python service Dockerfile created a
virtual environment using the default Python venv bootstrap
behaviour. This installed pip 25.0.1 into the application
environment even though pip was not required for service
execution.

The application dependency locks did not include this
implicitly installed build tool. Application dependency
assessment therefore did not establish the security status
of the complete runtime package inventory.

The underlying pinned Python runtime also contained an
ensurepip bootstrap wheel for pip 25.0.1.

## 3. Original vulnerability inventory

| Vulnerability | Severity | Reported fixed version |
|---|---|---|
| CVE-2025-8869 | MEDIUM | 25.3 |
| CVE-2026-13346 | MEDIUM | 26.2.0 |
| CVE-2026-1703 | LOW | 26.0 |
| CVE-2026-3219 | MEDIUM | 26.1 |
| CVE-2026-6357 | MEDIUM | 26.1 |
| CVE-2026-8643 | MEDIUM | 26.1.2 |

Original reported instances: 12.

## 4. Corrective implementation

The Program Owner approved a reusable shared Python
service build standard with:

- Multi-stage dependency installation and runtime assembly.
- Verified pip 26.2 build-time wheel.
- SHA-256 verification of build tooling.
- Virtual environment creation without installed pip.
- Hash-locked, binary-only application dependency installation.
- Dependency consistency verification.
- Runtime exclusion of installed pip and build workspace.
- Preservation of existing application dependency versions.
- Non-root ARM64 runtime images.
- Integration into the standard engineering build entrypoint.

The approved Python runtime base digest was not changed.
Existing CIAM and reference-service build paths were
not migrated as part of this activity.

## 5. Corrective validation

| Control | Result |
|---|---|
| Original vulnerability instances | 12 |
| Final reported image vulnerabilities | 0 |
| Original installed-package findings remaining | 0 |
| Locked dependency entries preserved | 40/40 |
| Automated regression | 1403/1403 PASS |
| Container financial checks | 17/17 PASS |
| Posting history checks | 25/25 PASS |
| Financial discrepancy | 0.0000 CAD |
| Final immutable image builds | 2/2 PASS |

Final local image identities:

- Account ledger: `sha256:1e4ed542c395fa1fdda7a5431a2a8e54a6cf37e4a922b945635265bd5c47ee24`
- API gateway: `sha256:6f36448fe23b854ff661fba2f2ddbe8199855390c204dbf63c4b13e9510db4a8`

The final security assessment used exact image identities,
a refreshed vulnerability database and no vulnerability
severity exclusions.

Zero reported vulnerabilities is a scanner observation,
not a guarantee of absence of vulnerable content.

## 6. Residual security exposure

The inherited Python runtime contains the bundled
ensurepip wheel for pip 25.0.1.

Controlled validation established that this wheel remained
readable and executable by the non-root service identity
when explicitly added to the Python import path.

Individual CVE exploitability was not established.

The Program Owner assigned inherited bootstrap-wheel
remediation to SEC-004 as a parallel security activity.

Required follow-up:

- Remove unnecessary inherited bootstrap tooling or
  replace it with verified patched tooling if required.
- Ensure vulnerable content is absent from final image layers.
- Rebuild affected images and repeat security assessment.
- Extend archive-level inventory coverage.
- Reconcile the residual finding through program governance.

Deleting a file in a downstream layer alone does not
establish removal from inherited image layers.

The build-context B310 finding also remains assigned to
SEC-004. HTTPS retrieval and SHA-256 verification are
implemented; redirect destination validation remains
a residual improvement.

## 7. Preventive controls

The hardened shared build standard is available for future
Python service implementation.

Existing engineering CI has been extended to include
ledger build and image scanning, banking regression and
shared security source parity verification.

Hosted execution of these changes remains pending at the
time of local engineering acceptance.

## 8. Owner disposition

Corrective implementation accepted.

Residual bootstrap-wheel and B310 remediation remain open.
No security policy exception or risk acceptance was granted.
Image publication and deployment are not authorized.

LIFE-M1 remains HOLD.

This RCA does not certify integrated platform capacity,
production readiness or completion of SEC-004.

## Hosted source-security corrective validation

PR #90 initial hosted Engineering CI run 51878969859
failed Source Security due to Bandit B310 in the shared
Python build-context downloader.

Corrective implementation replaced the generic URL opener
with an explicit HTTPS connection to files.pythonhosted.org,
default TLS certificate verification and rejection of
redirects and non-success responses.

Existing wheel SHA-256 verification and dependency pins
remain unchanged.

Local corrective validation:
- Downloader security checks: 15/15 passed.
- Fresh download and cached wheel retrieval: passed.
- Repository-wide Bandit 1.9.2: passed.
- No new scanner suppression or security exception.

Hosted Bandit 1.9.4 acceptance remains pending.

The inherited ensurepip bootstrap wheel remains assigned
to SEC-004. Image publication restrictions remain in force.
No separate RCA is required for this corrective iteration.
