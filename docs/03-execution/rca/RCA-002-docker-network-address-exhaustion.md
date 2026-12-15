# RCA-002 — Docker Network Address Exhaustion

## 1. Incident overview

| Attribute | Detail |
|---|---|
| Identified | December 14, 2026 |
| Workstream | WS02 — Engineering Foundation |
| Activity | WBS-002.04 |
| Governance reference | ISS-003 |
| Severity | High |
| Environment | Local simulation infrastructure |
| Technical status | Service restored |
| Governance status | Open — preventive actions pending |

## 2. Problem statement

During infrastructure regression following validation
image replacement, Docker failed to provision additional
networks.

Error:
"all predefined address pools have been fully subnetted"

DEV remained operational, while deployment of additional
environment infrastructure was interrupted.

No production customer impact was involved.

## 3. Root cause

### Technical root cause

Docker automatic subnet allocation exhausted the
available predefined address pools.

Existing projects and resilience simulation environments
consumed multiple automatically allocated subnets.

An allocated SIT subnet also overlapped with the host
LAN address range.

### Execution root cause

The deployment command attempted to recreate the full
infrastructure across all four environments simultaneously.

This exceeded the previously validated deployment scenario:

- DEV: 28 containers.
- SIT: 2 containers.
- PREPROD: 2 containers.
- PROD: 2 containers.
- Total: 34 containers.

Full simultaneous deployment was not required.

It also introduced a potential host-port conflict because
the routing overlays use the same fixed host port.

### Contributing factors

- No explicit environment-specific subnet allocation.
- Insufficient network capacity preflight checks.
- Deployment scope not checked against the approved scenario.
- Excessive reliance on configuration syntax validation.
- Incorrect subnet interpolation during initial remediation.

## 4. Corrective architecture

A dedicated private address range was allocated:

10.240.0.0/17

| Environment | Reserved range | Network capacity |
|---|---|---:|
| DEV | 10.240.0.0/19 | 32 |
| SIT | 10.240.32.0/19 | 32 |
| PREPROD | 10.240.64.0/19 | 32 |
| PROD | 10.240.96.0/19 | 32 |

Each environment uses explicitly assigned /24 subnets.

| Capacity measure | Per environment | Total |
|---|---:|---:|
| Available subnet slots | 32 | 128 |
| Defined networks | 23 | 92 |
| Reserved expansion slots | 9 | 36 |

Environment configuration files contain explicit subnet
assignments rather than dynamically constructed addresses.

The selected range was checked against the host routing
table and existing Docker networks at remediation time.

Future VPN or network configuration changes may require
additional overlap assessment.

## 5. Recovery actions

- Backed up Compose and environment configurations.
- Replaced automatic allocation with explicit IPAM.
- Validated subnet uniqueness and non-overlap.
- Removed affected simulation containers and networks
  without deleting persistent volumes.
- Preserved unrelated Docker projects.
- Recreated the complete DEV infrastructure.
- Verified persistent storage across other environments.
- Restored the approved 34-container validation scenario.
- Revalidated connectivity, isolation and routing.

No global Docker daemon configuration changes were made.

## 6. Validation results

| Validation | Result |
|---|---|
| Defined subnet uniqueness and overlap checks | 92/92 |
| Active Compose network configuration checks | 48/48 |
| DEV live network configuration | 12/12 |
| Integrated infrastructure regression | 46/46 |
| Routing regression | 12/12 |
| Persistent storage validation | 24/24 |
| Adaptive infrastructure validation | 93/93 |
| Unauthorized network attachment detection | PASS |
| Validation after restoring network isolation | 93/93 |

The 92 subnet checks validate configured address assignments.

Only 48 network definitions were resolved through the
active Compose configurations across four environments.

The remaining 44 definitions require additional
configuration-level verification.

## 7. Regression evidence

- [Restored infrastructure validation](../evidence/foundation-validation-2026-12-15T04-19-13-774Z.json)
- [Unauthorized network attachment detected](../evidence/foundation-validation-2026-12-15T04-20-19-098Z.json)
- [Network isolation restored](../evidence/foundation-validation-2026-12-15T04-20-59-667Z.json)

## 8. Engineering and delivery lessons

- Network address capacity is an infrastructure resource
  and must be planned alongside CPU, memory and storage.
- Validate deployment scope before issuing commands.
- Validate resolved subnet values, not only YAML syntax.
- Check host routing and existing network allocations.
- Preserve persistent data during infrastructure recovery.
- Keep unrelated projects outside remediation scope.
- Retain failed validation evidence alongside recovery evidence.
- Do not confuse logical environment isolation with
  physical infrastructure independence.

Incorrect deployment instructions and repeated subnet
interpolation errors increased remediation effort.

The initial remediation constructed invalid five-octet
IPv4 addresses. Explicit subnet assignments eliminated
this interpolation problem.

## 9. Preventive actions

| Action | Owner | Status |
|---|---|---|
| Explicit environment IPAM allocation | Infrastructure | Implemented |
| Restore approved deployment scenario | Engineering | Complete |
| Validate active network assignments | Engineering / QA | Complete |
| Verify all 92 resolved network definitions | Infrastructure / QA | Pending |
| Audit Compose callers for required environment files | Engineering | Pending |
| Automate subnet overlap and capacity preflight | Infrastructure | Pending |
| Improve deployment scope and port conflict checks | Engineering | Pending |
| Improve routing validation error diagnostics | Engineering | Pending |
| Validate resource capacity under WBS-005 | Infrastructure / SRE | Planned |

## 10. Closure criteria

- All configured network definitions verified.
- Compose callers reviewed for environment compatibility.
- Preventive controls implemented and tested.
- Final infrastructure regression passed.
- Evidence retained in the repository.
- Governance issue closure approved.

Technical recovery is complete for the tested deployment
scenario. Formal issue closure remains subject to
preventive action verification.

## Preventive control verification — December 15, 2026

- All 92 assigned subnets validated against the IPAM policy.
- Environment-specific Compose configuration enforced.
- Deployment preflight implemented in preflight.mjs.
- Scenario-driven deployment implemented in deploy-foundation.mjs.
- Approved deployment scope: 34 containers and 18 active networks.
- Docker network ownership and subnet conflict checks passed.
- All 13 visible IPv4 host routes assessed without conflict.
- Host-port availability validated through socket binding.
- Occupied-port negative test passed.
- Deployment enforcement negative test passed: 3/3.
- Controlled deployment completed successfully.
- Integrated network regression: 46/46 passed.
- Adaptive infrastructure regression: 93/93 passed.

Final regression evidence:
docs/03-execution/evidence/foundation-validation-2026-12-15T16-58-48-239Z.json

Corrective and preventive actions are locally verified.
CI IPAM enforcement remains subject to remote workflow verification.

Residual limitations:
- Direct Docker commands can bypass deployment preflight.
- Host checks reflect conditions at deployment time.
- The preflight currently supports the local macOS Docker environment.
- Partial deployment failures require controlled operator recovery.

ISS-003 remains open pending formal governance closure.
