# RCA-001 — Python Runtime Vulnerabilities

## 1. Incident overview

| Attribute | Detail |
|---|---|
| Identified | December 14, 2026 |
| Workstream | WS02 — Engineering Foundation |
| Activity | WBS-002.04 |
| Governance reference | ISS-002 |
| Severity | High |
| Environment | Development / Build / CI |
| Technical status | Local runtime remediation validated |
| Governance status | Open — preventive controls pending |
| Exception | EXC-009 |

## 2. Problem statement

Container vulnerability scanning identified security
vulnerabilities in Python package management tooling
included in the pinned application base image.

The findings prevented security approval of the
reference-service release candidate.

No production deployment or exploitation was observed.

## 3. Root cause

The pinned Python base image included pip 25.0.1,
which contained six reported vulnerabilities.

Upgrading pip to 26.3.1 addressed the original findings
but exposed additional vulnerabilities in its bundled
setuptools 70.3.0 dependency.

Removing standalone setuptools did not remove the
vendored copy distributed within pip.

Package management tooling was unnecessarily retained
in the application runtime environment.

## 4. Vulnerability inventory

### Original pip findings

| Vulnerability | Severity | Fixed version |
|---|---|---|
| CVE-2025-8869 | Medium | 25.3 |
| CVE-2026-13346 | Medium | 26.2.0 |
| CVE-2026-3219 | Medium | 26.1 |
| CVE-2026-6357 | Medium | 26.1 |
| CVE-2026-8643 | Medium | 26.1.2 |
| CVE-2026-1703 | Low | 26.0 |

### Vendored setuptools findings

| Vulnerability | Severity | Fixed version |
|---|---|---|
| CVE-2025-47273 | High | 78.1.1 |
| CVE-2026-59890 | Medium | 83.0.0 |
| GHSA-xmj3-9gf7-h52w | Low | 84.1.0 |

## 5. Corrective actions

- Introduced a hash-pinned pip bootstrap lock.
- Upgraded build-time pip to 26.3.1.
- Enforced hash verification and wheel-only installation.
- Explicitly selected the approved PyPI index.
- Applied isolated pip installation controls.
- Validated dependency consistency before removing tooling.
- Removed installed pip and setuptools from application
  runtime environments.
- Created a hardened Python runtime for routing components.
- Published the routing runtime using an immutable digest.
- Updated image validation to use Python package metadata
  instead of relying on pip.
- Introduced readiness-aware API regression testing.

## 6. Validation results

| Validation | Result |
|---|---|
| Reference-service OS vulnerability scan | 0 findings |
| Reference-service Python vulnerability scan | 0 findings |
| Locked dependency versions | 14/14 |
| Reference-service image validation | 10/10 |
| Reference-service API regression | 3/3 |
| Published routing runtime scan | 0 findings |
| Routing regression | 12/12 |
| Routing runtime security controls | 21/21 |
| Runtime identity and isolation checks | 6/6 |
| Local governance validation | PASS |
| Optimized Python governance validation | PASS |

Zero reported findings do not establish the absence
of all vulnerabilities.

Installed package management tooling is absent from
the tested runtime. This does not establish removal
of every historical layer or bundled bootstrap wheel.

## 7. Residual risk and exception

EXC-009 authorizes temporary build and CI exposure
from December 14, 2026 through January 13, 2027.

Scope:

- Initial pip bootstrap using the vulnerable base version.
- Initial CI runner pip used for bootstrap.
- Vendored setuptools exposure within pip 26.3.1.

Compensating controls include hash-pinned dependencies,
wheel-only installation, trusted package sourcing,
restricted permissions and disposable build environments.

Isolated pip mode does not eliminate every system-level
configuration risk.

A compromised build environment could still compromise
the resulting runtime artifact.

No runtime security exception is authorized.

Weekly exception review and remediation upon availability
of an acceptable upstream fix are required.

## 8. Engineering and delivery lessons

- Inspect vendored dependencies before assuming a
  package upgrade resolves all findings.
- Distinguish installed runtime exposure from build-time
  exposure and historical image layers.
- Avoid unnecessary image-layer restructuring before
  confirming the actual vulnerable component.
- Validate script argument contracts before execution.
- Do not assume package management tooling remains
  available after runtime hardening.
- Require readiness validation before artifact promotion.
- Treat dependency scans and container scans as
  complementary controls.

Unnecessary image-layer investigation and incorrect
validation commands increased remediation effort.

The initial empty API response recovered through retry;
its precise cause remains unconfirmed.

## 9. Preventive actions

| Action | Owner | Status |
|---|---|---|
| Shared hardened Python build controls | Engineering | Implemented locally |
| Governance CI bootstrap controls | Engineering | Local validation passed |
| Mandatory automated image scanning | Engineering / Security | Pending |
| Positive and negative security gate tests | Engineering / QA | Pending |
| Weekly EXC-009 review | Security / TPMO | Ongoing |
| Publish and reassess reference-service digest | Engineering | Pending |
| Enforce readiness before promotion | Engineering / QA | Pending CI integration |

## 10. Closure criteria

- Mandatory security checks integrated into CI.
- Positive and negative enforcement tests passed.
- Hardened reference-service artifact published and
  independently reassessed.
- Regression evidence retained.
- Preventive actions reviewed and assigned.
- Governance issue closure approved.

The build-time exception remains independently tracked
until remediated or formally expired.

## Remediation verification — December 15, 2026

- Isolated, hash-verified, wheel-only dependency installation implemented.
- Hardened reference-service image rebuilt successfully.
- Local runtime vulnerability scan: zero findings.
- Runtime image validation: 10/10 passed.
- Governance validation passed under normal and optimized Python execution.
- Hardened routing runtime published using an immutable image digest.
- Integrated network regression: 46/46 passed.
- Adaptive infrastructure regression: 93/93 passed.

Runtime remediation is complete and locally verified.

Remaining closure conditions:
- Mandatory CI security enforcement.
- Publication and verification of the hardened reference-service image.
- Formal issue closure following evidence review.

EXC-009 remains applicable to build-time and CI bootstrap exposure only.
No runtime vulnerability exception is authorized.
