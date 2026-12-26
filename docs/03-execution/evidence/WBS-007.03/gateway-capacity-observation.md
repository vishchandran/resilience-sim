# Gateway Capacity Incident — Engineering Observation

**Activity:** WBS-007.03
**Status:** Service recovered; residual capacity concern open
**Disposition:** Standalone RCA recommendation pending owner approval

## Incident

During local integration diagnostics, the Gateway container
terminated with exit code 137 and OOMKilled=true.

An additional Python diagnostic process had been launched
inside the live memory-constrained container.

The additional process is a suspected contributing trigger.
The precise memory allocation sequence and definitive
root cause were not independently established.

## Impact

- Temporary Gateway service interruption.
- Customer banking API availability affected in the
  synthetic validation environment.
- No reported financial discrepancy or financial data loss.

## Recovery

The Gateway was restarted using the existing image and
unchanged CPU and memory limits.

Authenticated customer ingress regression passed 24/24
following recovery.

Subsequent diagnostic probes were executed in disposable
containers instead of inside constrained live services.

## Residual observation

After the final CIAM recovery and customer regression,
Gateway memory consumption was observed at 57 MiB against
a 64 MiB limit.

Observed utilization: 89.06%.
Observed remaining headroom: 7 MiB.

This is a point-in-time resource observation, not a
capacity certification or proof of sustained headroom.

## Required follow-up

- Retain the incident evidence.
- Reconcile with integrated capacity validation and LIFE-M1.
- Assess the need for additional remediation through the
  Program Control Centre.
- Do not increase resource allocations without approval.

No standalone RCA identifier is assigned by this record.
No risk acceptance or governance closure is implied.


### Corrective CIAM deployment observation — December 26

Following the B104 correction, the authenticated HTTPS
regression passed 24/24.

- Gateway observed memory: 60.71 MiB / 64 MiB.
- Observed utilization: 94.86%.
- Remaining headroom: 3.29 MiB.
- No resource allocation changes.
- This observation is not a capacity certification.
- Existing capacity concern remains open for reconciliation.
- LIFE-M1 remains HOLD.
