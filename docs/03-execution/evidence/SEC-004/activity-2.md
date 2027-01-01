# SEC-004 Activity 2 engineering closure

**Passed for local Linux ARM64 qualification.** WBS-007 can resume. No production changes or release actions were taken.

The clean starting checkout was `feat/sec004-operational-automation` at `06f5d89bd244344bdcc3799d9f426d84e7600674`, one commit ahead of origin. HEAD is unchanged. Changes remain uncommitted.

## Results

- Both signed Alpine 3.25 indexes and all 11 signed APKs passed apk verification against the pinned Python base. Main revision was v3.25.1-148-g43f5570bc37 and community was v3.25.1-150-gb47dba56081. The real upgrade performed two pre-upgrades and nine subsequent upgrades. The other 27 installed records came from the base.
- Two independent acquisitions yielded identical locks. Four uncached build pairs matched the complete installed database byte for byte. Each build used a locally present pinned base, disabled pulls and RUN networking, replayed the apk cache with --no-network and installed service dependencies from 28 hash-checked wheels. Repeatability covers inputs and installed inventories. OCI image IDs differed between builds.
- The first two pairs passed the existing security comparison and 10 SQLite checks per image. Both published baselines contained CVE-2026-154739 and CVE-2026-154740 in sqlite-libs 3.54.1-r1. Each pair resolved four occurrences with zero remaining or introduced findings across all scanned severities. Trivy configuration IDs were checked through the saved OCI descriptors. The validation probe baseline and managed PostgreSQL dependency also had zero findings.
- All 837 security tests passed with no skips. The full regression ran against the first qualified Python runtime with source-bound application dependencies. All 38 reference-service tests, 10 PostgreSQL, 17 CIAM and 12 gateway scenarios passed. Regression application image cleanup passed. The service image passed all ten image checks including 27 dependency versions. Two additional pairs exercised the permanent offline replay and smoke test only.
- The first staging attempt missed telemetry modules. The corrected lock covers all four application sources. Early scanner comparisons stopped on manifest versus configuration identity. The corrected code verifies the digest chain. Published SQLite and base SQLite versions are independently checked.

## Identities and integrity

Base `python:3.12-alpine@sha256:bc21b0346f531d55bcf3759f1f03df668fa0f0ba6bb1f5fa50f395f9dd680ea7`

Transaction lock SHA-256 `d0dd9b7c6582533a74ffdeb8f835496f397be7446aff520e87a368652af1461e`

Installed database SHA-256 `1c90a0f4fbf8f66c3848173146ee512a965e6787240f4bf71d7d5356b54995fc`

Retained base archive SHA-256 `8ea21fa4ac64df9d4627bd92a5407303e435cc7e92956211420b4280ad279eb2`

Scanner database SHA-256 `8fc6aee6ac06632189d18e6b1a30ded7aec23b5baca0c7223c8a9976ed11a135`

| Run | Component | Local Docker identity |
|---|---|---|
| 20270101T020153Z-1 | python-runtime | `sha256:49684bca2432841a9636c1545ae17d3443523724bc0e2fda31a40b1a8ae89003` |
| 20270101T020153Z-1 | reference-service | `sha256:ec81cef90b633c4a3b6212fbc91449c3562fb876371babdffe06e5894365613a` |
| 20270101T020206Z-2 | python-runtime | `sha256:c3e8da588cca85e2c5a89dcd0426354e021de23255b9972b06b41a3260a784f4` |
| 20270101T020206Z-2 | reference-service | `sha256:ee52dbcfe9dc036fda78f8a566466aed6a6d733ca49268b0f879e542a4027a0a` |
| 20270101T020455Z-644771 | python-runtime | `sha256:24eaed8fbadf5e1808de003c1c36d9aa756aae0b819e40badb6aa2f871f927e3` |
| 20270101T020455Z-644771 | reference-service | `sha256:38f8eea26f0f8f6a3dcaad53432ffa557d693a6c10d6d57707fce3e65d754c4b` |
| 20270101T020511Z-644772 | python-runtime | `sha256:ff99e74ab999f75b136e0ee07365b58f7f0bab856eab02c9b8f35c63c4414ec3` |
| 20270101T020511Z-644772 | reference-service | `sha256:bbc3d9a26f88ea3f016695db1af2b16f5e7c992ab53d6a0a5fc71a0c2c17615a` |

## Complete installed Alpine inventory

| Package | Architecture | Base | Candidate |
|---|---|---|---|
| .python-rundeps | noarch | 20261208.013411 | 20261208.013411 |
| alpine-baselayout | aarch64 | 3.8.0-r0 | 3.8.0-r0 |
| alpine-baselayout-data | aarch64 | 3.8.0-r0 | 3.8.0-r0 |
| alpine-keys | aarch64 | 2.6-r0 | 2.6-r0 |
| alpine-release | aarch64 | 3.25.0-r0 | 3.25.1-r0 |
| apk-tools | aarch64 | 3.0.11-r0 | 3.0.15-r0 |
| busybox | aarch64 | 1.38.0-r9 | 1.38.0-r13 |
| busybox-binsh | aarch64 | 1.38.0-r9 | 1.38.0-r13 |
| ca-certificates | aarch64 | 20261020-r0 | 20261020-r0 |
| ca-certificates-bundle | aarch64 | 20261020-r0 | 20261020-r0 |
| gdbm | aarch64 | 1.26-r0 | 1.26-r0 |
| keyutils-libs | aarch64 | 1.6.3-r4 | 1.6.3-r4 |
| krb5-conf | aarch64 | 1.0-r2 | 1.0-r2 |
| krb5-libs | aarch64 | 1.22.3-r0 | 1.22.5-r0 |
| libapk | aarch64 | 3.0.11-r0 | 3.0.15-r0 |
| libbz2 | aarch64 | 1.0.8-r6 | 1.0.8-r6 |
| libcom_err | aarch64 | 1.47.4-r0 | 1.47.4-r0 |
| libcrypto3 | aarch64 | 3.5.10-r0 | 3.5.10-r0 |
| libffi | aarch64 | 3.8.2-r1 | 3.8.3-r0 |
| libintl | aarch64 | 1.0-r0 | 1.0-r0 |
| libncursesw | aarch64 | 6.6_p20261114-r0 | 6.6_p20261114-r0 |
| libnsl | aarch64 | 2.0.1-r2 | 2.0.1-r2 |
| libpanelw | aarch64 | 6.6_p20261114-r0 | 6.6_p20261114-r0 |
| libssl3 | aarch64 | 3.5.10-r0 | 3.5.10-r0 |
| libtirpc | aarch64 | 1.3.5-r1 | 1.3.5-r1 |
| libtirpc-conf | aarch64 | 1.3.5-r1 | 1.3.5-r1 |
| libuuid | aarch64 | 2.42.4-r3 | 2.42.4-r3 |
| libverto | aarch64 | 0.3.2-r2 | 0.3.2-r2 |
| musl | aarch64 | 1.2.6-r7 | 1.2.6-r9 |
| musl-utils | aarch64 | 1.2.6-r7 | 1.2.6-r9 |
| ncurses-terminfo-base | aarch64 | 6.6_p20261114-r0 | 6.6_p20261114-r0 |
| readline | aarch64 | 8.3.3-r1 | 8.3.3-r1 |
| scanelf | aarch64 | 1.3.11-r0 | 1.3.11-r0 |
| sqlite-libs | aarch64 | 3.54.1-r0 | 3.54.1-r2 |
| ssl_client | aarch64 | 1.38.0-r9 | 1.38.0-r13 |
| tzdata | aarch64 | 2026f-r0 | 2026f-r0 |
| xz-libs | aarch64 | 5.8.5-r0 | 5.8.5-r0 |
| zlib | aarch64 | 1.4-r0 | 1.4-r0 |

## Changed files

- `scripts/engineering/security/compare-locked-candidates.mjs`
- `scripts/engineering/security/qualify-locked-candidates.sh`
- `scripts/engineering/security/verify-qualification-targets.mjs`
- `config/security/sec004-alpine-transaction.json`
- `scripts/engineering/security/alpine-transaction.mjs`
- `scripts/engineering/security/local-scan-identity.mjs`
- `tests/functional/security/alpine-repeatability.sh`
- `tests/unit/security/alpine-transaction.test.mjs`
- This report at `docs/03-execution/evidence/SEC-004/activity-2.md`

## Replay and retained evidence

From the repository root with the pinned base locally available, run

```sh
export SEC004_OPERATIONAL_MODE=qualify
bash tests/functional/security/alpine-repeatability.sh output/sec004-transaction-06f5d89/v2
```

The new qualification path is separate from the legacy single-package workflow. The command `node scripts/engineering/security/alpine-transaction.mjs acquire NEW_DIRECTORY` resolves a fresh snapshot from the live repositories. Replay uses the retained material and the checked lock. For the qualified runs, each run directory contains the generated recipes, build logs, installed database, scan reports and proofs, target verification and SQLite results. The parent directory contains the published scans, shared database, PostgreSQL gate and initial diagnostic evidence. The v2 directory holds the independent acquisition, security-final.log, functional log, repeat.log, base.tar and checksums.sha256. Binary inputs and detailed logs are local under ignored output. Preserve that directory for offline reuse.

## Restrictions

No production Dockerfile was changed. No PR was created or authorized, no merge, publication, deployment or issue closure occurred. No release authority is implied. Durable external retention, redistribution licensing, separate capacity and recovery qualification and production adoption remain outside this result. Local images and diagnostic artifacts were retained.

## Vulnerability database freshness policy refinement

On January 1, 2027, four workflows stopped at the shared scan database validator because Trivy reported a database content timestamp older than 24 hours. The retained investigation at `$HOME/.resilience-sim/evidence/SEC-004-OPERATIONS/2027-01-01/database-freshness/` records three independent acquisition paths with identical database hashes and timestamps. The evidence supports an upstream publication delay, while its exact cause remains unverified. The original incident evidence is preserved.

The Program Owner approved using the latest database successfully acquired by Trivy as the authoritative intelligence source. The validator therefore continues to require fresh acquisition, local snapshot age below 24 hours, database integrity, schema, metadata and timestamp checks. It no longer blocks on database content age or provider `NextUpdate`. An overdue provider deadline emits a visible warning and the output reports content age, local snapshot age and deadline status. Severity policy and all authorization controls remain unchanged.

The focused policy and existing scanner tests pass 12/12. The full security unit suite passes 843/843. The change is limited to `verify-scan-db.mjs` and its deterministic policy tests. No application or image qualification was repeated. Hosted engineering validation remains required. The operational lesson is to distinguish provider publication freshness from the age of the locally acquired snapshot, while retaining explicit warning evidence when provider freshness is overdue.
