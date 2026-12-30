# Validation report

Baseline: Final Policy Fix. Release changes: frontend styling, lifecycle indicator, document sorting, recent audit dashboard, explicit preservation limitations, documentation and isolated test/backup scripts. Business logic unchanged.

Executed in authoring environment: SQLite API suite, 26 passed (55.13 s). Includes direct authorization guards, restricted download, preservation permissions, concurrent revision (SQLite only), real on-disk byte tampering, migration, signature workflow and policy inheritance. JavaScript syntax checked with Node. Shell scripts syntax checked with bash. PostgreSQL and Docker executables unavailable; PostgreSQL concurrency and actual backup/restore remain unverified. Browser direct localhost navigation blocked by environment policy.

## Acceptance on Docker

Run `bash scripts/test-postgres.sh` for isolated PostgreSQL tests. For backup/restore use a disposable project, create and release a sample, record file SHA-256, back up, create a second document, restore, verify second document absent and first download hash unchanged. Check audit and role grants. Never use production data for this drill. For browser smoke use fresh demo database; test script creates a document and exercises navigation. Manually check restricted viewer download, archive/signature permissions and migration transfer button. No production certification or security audit claimed.

## Publication cleanup

The previous results above are historical. The owner reported successful manual lifecycle testing after the release UI update. The publication cleanup changes documentation and ignore rules only. A fresh local SQLite run was attempted but exceeded the execution time limit after 13 passing tests; no complete new result is claimed. PostgreSQL, backup/restore and browser results are not independently verified in this cleanup. GitHub Actions is configured to run SQLite and PostgreSQL tests after push.
