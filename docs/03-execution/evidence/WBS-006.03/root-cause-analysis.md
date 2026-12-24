# WBS-006.03 — Root cause analysis

## RCA A — Migration validation compatibility

### Symptoms and impact

The existing schema validation harness assumed one migration
per service and reserved V002 and V003 for synthetic probes.
These assumptions conflicted with actual Ledger migrations.

The defect affected validation reliability. No financial
implementation failure was established.

### Confirmed root cause

Hardcoded migration counts, filenames and probe versions.

### Corrective and preventive actions

Derive the migration inventory from service migration files.
Allocate probe versions after the highest existing version.
Preserve historical checksum and rollback validation.

### Retest

190/190 schema and migration regression checks passed,
including 72 cross-database access denials.

### Residual risk

Future migrations introducing new business tables may require
intentional updates to expected schema inventory.

Technical remediation validated. Governance reconciliation pending.

## RCA B — Security scanner prerequisite

### Symptoms and impact

The initial source security assessment failed before scanning
because the active governance Python environment lacked Bandit.

No financial or runtime implementation failure was established.

### Confirmed root cause

The scanner command relied on the active Python interpreter
without verifying the required scanner dependency.

### Corrective and preventive actions

Use a dedicated security validation environment.
Explicitly select its Python interpreter and verify Bandit
availability and version before executing the security scan.

### Retest

Bandit 1.9.4 scanned 8,507 lines.
Zero high and zero medium findings.
All 57 additional low findings reconciled as test assertions.

### Residual risk

Future local validation environments require prerequisite
verification. No new scanner suppression was introduced.

Technical remediation validated. Governance reconciliation pending.

## Evidence references

- compatibility-inspection.txt
- compatibility-correction.txt
- migration-regression.txt
- source-security-initial-failure.txt
- source-security.txt
- low-findings-review.txt

Formal governance RCA identifiers and closure records will
be reconciled during the consolidated governance update.
