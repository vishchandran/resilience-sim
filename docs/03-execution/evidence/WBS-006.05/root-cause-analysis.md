# WBS-006.05 — Root Cause Analysis

## 1. Scope and disposition

This analysis covers concurrent ledger reservation and
commitment validation, validation tooling defects, and
component-level performance characterization.

No production incident, financial integrity defect,
architecture change, or permanent infrastructure
allocation change has been established or authorized.

RCA identifiers below are local to WBS-006.05 and do not
assign program-level governance RCA identifiers.

## 2. RCA-00605-A — Historical checksum comparison

### Symptom and impact

Initial baseline verification compared the historical
WBS-006.03 permissions implementation against the
subsequently updated WBS-006.04 implementation.

The mismatch prevented baseline acceptance.

### Confirmed cause

The validation procedure did not distinguish historical
artifact revisions from the current implementation.

### Corrective action

Verify historical artifacts against their corresponding
accepted Git revisions and verify current implementation
against the current accepted baseline.

### Retest and disposition

Revision-aware baseline verification passed.

Historical validation reported 30/30 evidence checksums,
7/7 implementation checksums, and 10/10 authorization
restrictions verified.

Corrective validation passed. Original local temporary
evidence availability remains subject to Section 9.

## 3. RCA-00605-B — Acceptance schema mismatch

### Symptom and impact

Baseline verification terminated with a KeyError while
reading historical acceptance authorization fields.

### Confirmed cause

WBS-006.03 and WBS-006.04 used different field names
for equivalent authorization restrictions.

### Corrective action

Inspect the actual acceptance schemas and use explicit
revision-specific field mappings.

### Retest and disposition

Corrected baseline verification passed.

Preventive control: validate artifact schemas before
asserting historical acceptance fields.

## 4. RCA-00605-C — Inherited reporting identifier

### Symptom and impact

The inherited financial commitment validation harness
reported WBS-006.04 while executing WBS-006.05 tests.

This created an activity attribution ambiguity.

### Confirmed cause

The inherited harness retained its original activity
identifier and acceptance summary.

### Corrective action

Preserve the inherited summary and emit a separate
WBS-006.05-specific acceptance summary.

### Retest and disposition

Activity-specific concurrency and performance summaries
were subsequently produced.

Corrective validation passed. The inherited identifier
remains visible as historical reporting context.

## 5. RCA-00605-D — Commitment response attribution

### Symptom and impact

The initial persistent-session performance run completed
the one-, two-, and four-worker tiers but terminated
during the six-worker tier.

The response included SQLSTATE 55P03 and a subsequent
journal identifier and SQLSTATE 00000.

The original parser could not reliably associate the
response with the corresponding commitment attempt.

The financial outcome of the interrupted six-worker
workload was not established by that run.

### Confirmed cause

The original validation harness relied on textual
response parsing that did not reliably attribute
database errors and successful results to operations.

The database also reported a genuine account-row
lock timeout.

The exact historical response ordering mechanism was
not independently established. Stream buffering and
response boundary handling remain possible contributors.

### Additional validation defect

The original performance harness asserted successful
outcomes before completing financial reconciliation.

This could terminate the test before establishing
the financial outcome of unsuccessful attempts.

### Corrective action

Use structured server-side response capture containing
operation identity, requested and returned journal
identity, SQLSTATE, error context, and server duration.

Separate client elapsed time, statement duration,
and server function duration.

Reconcile successful and failed operations before
asserting unexpected error conditions in the corrected
base performance harness.

### Retest

Controlled harness validation passed five scenarios:

- Successful commitment.
- Controlled account-row lock timeout.
- Unchanged financial state after timeout.
- Successful retry using the same operation identity.
- Idempotent replay without additional mutation.

The controlled lock timeout returned SQLSTATE 55P03
with approximately 508.183 ms client elapsed time.

The corrected four-tier workload completed 390/390
commitments with zero financial discrepancies.

Evidence:

- harness-runtime-validation.txt
- harness-verification.txt
- performance-harness-original.py
- step-2.6.4-performance.txt

### Residual limitations

The structured measurement wrapper introduces overhead.
Server function duration does not independently measure
outer transaction commit durability.

The clearing comparison wrapper is a success-path
diagnostic. Its independent-account balance assertions
may terminate a failed workload before full reconciliation.

Future diagnostic timeout handling must reconcile
financial outcomes before asserting workload success.

Corrective validation passed for the exercised cases.
The exact historical output ordering cause remains
unverified.

## 6. RCA-00605-E — Shared clearing lock contention

### Symptom

Concurrent commitments against a shared clearing account
exhibited elevated latency and variable throughput.

### Confirmed findings

The shared clearing workload observed up to five
blocked workers and five lock waiters.

The independent clearing diagnostic observed zero
blocked workers and zero lock waiters in the samples.

The approved shared clearing architecture therefore
exhibits measurable account-row lock contention.

### Financial impact

All accepted comparison workloads reconciled without
duplicate commitments or unexplained financial
discrepancies.

No financial integrity defect was identified.

### Diagnostic results

At 0.25 CPU and 96 MiB memory:

- Shared clearing: 69.527 TPS, P95 197.397 ms.
- Independent clearing: 43.982 TPS, P95 287.472 ms.

At 0.50 CPU and 96 MiB memory:

- Shared clearing: 315.612 TPS, P95 65.724 ms.
- Independent clearing: 160.099 TPS, P95 99.804 ms.

Removing observed shared-account lock contention did
not improve throughput in these experiments.

### Disposition

Retain the approved shared clearing architecture.

Independent clearing remains a diagnostic configuration,
not an approved accounting architecture change.

The causal contribution of lock contention to total
latency requires further controlled characterization
if integrated performance requirements are not met.

Evidence:

- clearing-comparison-validation.txt
- cpu-sensitivity-validation.txt
- performance-baseline.json

## 7. RCA-00605-F — CPU saturation and sensitivity

### Confirmed findings

Both clearing configurations at 0.25 CPU experienced
throttling in 100 percent of measured CPU periods.

Increasing the temporary allocation to 0.50 CPU
improved observed throughput:

- Shared clearing: 4.539 times.
- Independent clearing: 3.640 times.

Observed P95 latency decreased by 66.70 percent and
65.28 percent respectively.

CPU throttling remained observable at 0.50 CPU.

### Hypothesis

Shared clearing serialization may reduce simultaneous
runnable-worker competition for CPU resources.

This could contribute to its observed throughput
advantage over independent clearing.

The hypothesis has not been independently established.

### Memory assessment

No memory exhaustion or OOM termination was observed
in the accepted comparison workloads.

The isolated six-worker characterization reached
86.92 percent sampled memory utilization.

Memory headroom is therefore workload-dependent and
requires integrated capacity validation.

### Disposition

Retain the existing 0.25 CPU and 96 MiB allocation.

The temporary 0.50 CPU allocation was restored before
runtime resource acceptance and cleanup.

Do not interpret these results as production sizing,
sustained throughput, or end-to-end SLA certification.

### Measurement limitations

- Short closed-loop workloads.
- Single comparison run per configuration.
- Limited resource samples.
- Potential run-order and scheduling effects.
- CPU counter windows not precisely aligned.
- Aggregate throttled time is not wall-clock delay.
- Active reservation volume sensitivity not evaluated.

Evidence:

- six-worker-characterization.txt
- clearing-comparison-validation.txt
- cpu-sensitivity-validation.txt
- performance-baseline.json

## 8. RCA-00605-G — zsh reserved-variable collision

### Symptom

Acceptance preflight terminated with:

    zsh: command not found: shasum

### Confirmed cause

The shell variable named path is tied to PATH in zsh.
Assigning a script filename to path changed command
resolution within the subshell.

### Corrective action

Replace path with SCRIPT_FILE and verify command
availability before executing checksum operations.

### Retest

Corrected acceptance preflight completed successfully.
All four implementation checksums matched.

No repository or database changes resulted from
the failed preflight.

Evidence:

- acceptance-preflight-initial-failure.txt
- acceptance-preflight-corrected.txt

Corrective validation passed.

## 9. RCA-00605-H — Temporary evidence availability

### Symptom and impact

Historical evidence stored under /tmp and a temporary
Python virtual environment were unavailable when
execution resumed on December 24.

This affected local evidence availability and the
ability to reuse the original validation environment.

### Confirmed finding

The expected temporary files and environment were
not present when inspected.

The exact deletion or cleanup mechanism was not
independently established.

### Corrective action

Use persistent directories:

    ~/.resilience-sim/evidence/WBS-006.05/
    ~/.resilience-sim/venvs/wbs-006/

Record evidence checksums and preserve original
failed outputs when available.

### Residual limitation

Historical conversational evidence remains available,
but missing raw local artifacts must not be represented
as original checksum-verified files.

Any recovered transcript must be explicitly identified
as reconstructed or conversation-derived evidence.

No original historical checksum may be fabricated.

The isolated six-worker characterization is supported
by runtime evidence, but its original inline execution
script was not retained as a standalone source artifact.

## 10. Historical acceptance documentation discrepancy

WBS-006.04 acceptance documentation reported 18
acceptance scenarios.

Historical source inspection identified 17 distinct
extended COM scenario identifiers, COM-01 through
COM-17.

The core validation contained 11 distinct scenario
identifiers, with COM-11 covered by extended validation.

The historical 50/50 extended financial checks and
240/240 combined checks remain unchanged.

Record this discrepancy for governance reconciliation.
Do not silently modify historical acceptance artifacts.

## 11. Residual engineering obligations

| Obligation | Proposed disposition |
|---|---|
| Sustained ledger throughput | Integrated performance validation |
| CPU allocation and headroom | Integrated resource sizing |
| Memory headroom under combined workload | Integrated capacity validation |
| Active reservation volume sensitivity | Integrated performance validation |
| Shared clearing contention under mixed GMT/Wire traffic | Integrated workload validation |
| End-to-end payment latency and throughput | Integrated performance validation |
| Settlement debit-normal aggregate reconciliation | Extend integrated financial reconciliation |
| Reproducible isolated characterization | Retain reproducible comparison harness and document historical limitation |
| Historical evidence completeness | Resolve or explicitly accept evidence limitation before closure |
| Diagnostic failure-path reconciliation | Correct before using diagnostic wrapper for timeout acceptance |
| Independent PostgreSQL security clearance | Existing security issues 30 and 31 |

These are proposed carry-forward obligations, not
authorization to change the approved schedule,
architecture, resource baseline, or security policy.

## 12. Overall disposition

Accepted component experiments demonstrate financial
integrity under the exercised concurrency workloads.

The performance baseline contains 1,290 successful
commitments across separate accepted experiments.

No ledger implementation defect was identified.

Engineering acceptance remains subject to evidence
integrity, source security validation, hosted CI,
and controlled merge.

Governance acceptance and publication remain separate.

No production performance certification, deployment,
image publication, independent security clearance,
or security risk acceptance is authorized.


## Supplemental RCA consolidation

### RCA-00605-I — Security scan comparison methodology

The initial security comparison used different scan scopes
and inconsistent filename representations.

This prevented reliable attribution of new findings.

Corrective action:
- Compare equivalent scan scopes.
- Normalize source paths.
- Separate inherited findings from WBS-006.05 findings.
- Preserve original scanner reports.

The inherited B310 finding remains outside WBS-006.05
closure scope and requires separate WBS-004.03 disposition.

### RCA-00605-J — Failed commitment reconciliation SQL

Bandit identified dynamically constructed SQL in the
performance validation harness.

UUID canonicalization constrained the original inputs.
No exploitable production SQL injection was established.

Corrective action:
- Use fixed SQL statements and psql variable binding.
- Preserve financial reconciliation assertions.
- Reconcile dependent implementation checksums.
- Validate the controlled failure and recovery path.

Supporting evidence:
- security-sql-regression-initial-failure.txt
- security-sql-regression-corrected.txt
- failure-path-regression.txt
- final-source-security.txt

### RCA-00605-K — Outbox reconciliation correction

The failure-path reconciliation required correction during
controlled security regression.

The original failure and subsequent correction are retained.
Detailed cause, implementation changes and retest outcomes
are recorded in the supporting evidence.

Supporting evidence:
- outbox-reconciliation-correction.txt
- failure-path-regression.txt

### RCA-00605-L — External runtime inventory discrepancy

A recovery validation reported successful financial
reconciliation and internal temporary resource cleanup,
but the external Docker inventory comparison detected
an identifier change.

The external inventory discrepancy must not be represented
as an exact inventory restoration PASS for that run.

Current inspection found no residual WBS-006.05 resources.
Historical attribution remains limited by available evidence.

### Evidence preservation and residual obligations

- Preserve original failed and successful validation evidence.
- Preserve historical performance baseline checksums.
- Do not reconstruct missing historical checksums.
- Distinguish recovered transcripts from original raw files.
- Retain shared clearing contention and CPU saturation findings.
- Retain integrated capacity and end-to-end performance obligations.
- Retain independent image security restrictions.
- No permanent CPU allocation or clearing architecture change.
- No production performance certification.
- No governance publication authorization.
