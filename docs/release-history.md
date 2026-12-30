# TDMS 1.0.0-rc.3 — portfolio release candidate

ISO 11442-inspired technical document management demonstration, based on v5. FastAPI, SQLAlchemy Core, PostgreSQL, physical file storage, Alembic and browser UI.

## Run locally

Stop v5 first (port 8001). Extract into a separate folder. Run `docker compose up --build` and visit http://127.0.0.1:8001. Swagger API: http://127.0.0.1:8001/docs. New project volumes are recommended; no v5 data migration is promised.

Local demo accounts: engineer / 123456, reviewer / 123456, viewer / 123456, admin / 123456. Override initial passwords with TDMS_ENGINEER_PASSWORD, TDMS_REVIEWER_PASSWORD, TDMS_VIEWER_PASSWORD, TDMS_ADMIN_PASSWORD environment variables in the application container before first startup. Defaults are public demo credentials; never expose this application to the internet. Sessions are opaque random bearer tokens, stored hashed server-side, expire after eight hours and are revoked at logout. UI keeps token in memory. Passwords use salted scrypt. No JWT.

Admin can create users, change roles, deactivate accounts, reset passwords and replace role permissions using checkboxes. Default roles are seeded only on first initialization. At least one active administrator must retain both management permissions. No MFA, per-document ACL or production authentication hardening yet. Audit records use usernames. Admin is not automatically an engineer or reviewer.

## Demo workflow

Sign in as engineer, create document, upload sample A, submit, logout. Sign in as reviewer, approve and release, logout. Sign in as engineer, revise from A, upload sample B, submit; reviewer approves and releases. Check historic archive and audit. Duplicate working files are retired only if verified identical to original. Use samples/ for synthetic test files.

## Tests

`python3.12 -m venv .venv && source .venv/bin/activate` then `pip install -r requirements.txt` and `python -m pytest -q`. SQLite is the default test backend. For PostgreSQL use TDMS_TEST_DATABASE_URL pointing at a **disposable dedicated test database**: tests drop tables. Never point it at live data. CI configuration inherited from v5. PostgreSQL and browser testing of this RC remain pending.

## Limitations

Clone and human-entered equivalent/essential assessments are supported; the latter require both replica and approve permissions. Records tab supports append-only revision notices, protection notices, signature references, archive-master plans and migration plans. These are records only: no actual archive-master conversion, original status transfer, digital signature verification, enforced protection notices, structured revision notices or legal hold. Existing v5 storage/transaction recovery limitations remain. Alembic baseline is intended for fresh databases. See docs/architecture.md. No ISO compliance certification claimed.

## RC.3 scope
Administration now separates Users, Roles and User access. Create role is explicit; unused roles can be deleted. User access is read-only and reflects inherited permissions. Role changes affect all assigned users. This is an incremental candidate, not feature complete: archive master, migration, signatures and protection remain as described above. PostgreSQL and browser integration must be verified before release.

## RC.5 changes and limitations
- Preservation evidence uploads: archive master, signature evidence, migration candidate. Reviewer permission required. Format transfer retains former original bytes and records provenance; human assessment is not automated format validation or cryptographic signature verification.
- Audit text filtering, local time and visual refinements.
- Existing protection notices remain informational; revision notice is optional. Full UI redesign, coordinated backup/restore and live PostgreSQL/browser verification remain outstanding. Not a feature-complete or production-certified release.
- Use a fresh Compose project for testing. Do not remove existing volumes unless data loss is intended.

## RC.5 preservation update

Archive Master Management is separate from Historic Archive. Internal copy creates a byte-identical protected replica from the current controlled original; manual upload remains available. Both require a human assessment and a separate verification action. Retention and fidelity are recorded as descriptive evidence, not automated retention enforcement. No automatic format conversion or PDF/A validation is implemented. Signature and migration have separate forms and permissions. New databases seed the new permissions; existing databases require an administrator to grant them explicitly in Administration (existing grants are not overwritten). Engineer defaults: create_archive_master, prepare_migration. Reviewer defaults: create_archive_master, verify_archive_master, upload_signature, prepare_migration, authorize_migration. Verification is human attestation plus integrity check, not ISO certification. Automatic creation on release, signature enforcement, protection enforcement, mandatory revision notices, backup/restore and PostgreSQL/browser integration tests remain pending.

Validation: 15 SQLite API tests passed; JavaScript syntax checked. Docker/PostgreSQL and browser runtime not tested in this environment.

## RC.5 expanded update

- Release creates an archive preparation request (not an automatically verified archive file). Archive Master screen supports internal copy, manual upload and Ghostscript PDF/A-2 conversion of PDF input. Conversion output requires human assessment; no independent PDF/A conformance validator or STEP converter is bundled.
- Retention date is evaluated on read; due items are flagged for review, never automatically deleted. Legacy free-text retention remains unscheduled.
- Reviewer can set issue signature and restricted-access policies before release. Signature evidence must be human verified if required. Restricted access gates download, replica, revision and preservation operations; not a DRM system. Metadata remains visible. Policies carry forward to revisions. Existing databases need `restricted_access` granted to appropriate roles manually.
- Revision notice is required before submitting subsequent revisions. Free-text content is not semantically validated.
- Signature and migration have separate navigation; UI has revised visual styling, not a complete UX rebuild.
- Windows offline backup scripts (run from project root): `powershell -ExecutionPolicy Bypass -File scripts/backup.ps1`; restore with `powershell -ExecutionPolicy Bypass -File scripts/restore.ps1 -Source backup-YYYYMMDD-HHMMSS -ConfirmReplace`. Restore is destructive; test on a disposable instance first. Keep backup folders private (contain credentials and documents). Stop all other writers during backup. Scripts are not integration-tested here; restore is not atomic across DB and files. Do not use on production data.
- SQLite API regression tests and JavaScript syntax checked; PostgreSQL/Docker/browser and backup/restore integration not tested in this environment.

### RC.5 UI hotfix
Fixed undefined issue in createForm by moving issue policy and revision notice controls into the selected issue workflow. Fixed main auto margins and grouped navigation with local SVG icons. No database schema or backend changes. To retain existing Docker volumes, replace frontend/app.js, frontend/index.html and frontend/styles.css in the existing project and run docker compose up --build -d. Browser smoke script in tests/browser is optional and creates test data; use only on a disposable database. API tests passed (17); browser execution was blocked by the local Chromium administrator policy, so browser verification remains pending.

### RC5 workflow update
Demo passwords: `123456` for all four built-in accounts; localhost only. Startup upgrades unchanged legacy demo passwords and grants new signature permissions once. Existing custom passwords remain unchanged. Signatures require structured metadata and five human checks; no cryptographic verification. Automatic PDF/A candidate generation runs synchronously on release, with manual fallback for unsupported formats or conversion failure. Existing released issues are not backfilled. Retention default is configurable via TDMS_RETENTION_DAYS (3650); no automatic deletion. PDF/A conformance and CAD conversion are not independently validated. Dedicated management pages hold evidence forms; Records is primarily history (manual notices remain). Browser and PostgreSQL integration not verified in this update.

### Preservation and revision update
Existing database schema and volumes are unchanged. Back up before updating. Revision policy defaults to simplified for legacy issues; reviewer can select formal before submission. New revisions receive a draft notice record. Formal notices require change, location, impact and effective timing. Archive creation on release retains the existing PDF/A candidate conversion; unsupported formats require manual preparation. Duplicate archive bytes are rejected; an alternative requires both create and verify permissions, explicit justification and a different filename extension (a conservative proxy, not format validation). Existing duplicate records are retained. Independent PDF/A/STEP validation and controlled same-format replacement are not implemented. Signature upload is restricted to approved unreleased issues. Demo passwords are not suitable for production.

### RC5 Signature Fix
Use the same Compose project name and existing volumes when upgrading. Rebuild with `docker compose up -d --build`; do not use `down -v`. Signature metadata validation is conditional for paper location; electronic location is cleared. Duplicate signature bytes per issue are rejected. Signature form has inline validation, cancel, and structured metadata display. Records no longer offers manual signature references; legacy records remain readable. Human verification is not cryptographic validation.

### Final polish update
- Archive assessment accepts verify or reject using the existing verify_archive_master permission. Rejected candidates are retained for traceability, excluded from accepted status, and can be replaced by a new candidate of the same format. Decisions are final for that candidate.
- Restricted content download is checked server-side; additional mutation checks cover migration transfer, signature verification, working upload, records and approval/release. Register metadata remains visible by design; this is not a confidential metadata isolation system.
- PDF/A conformance remains independently unvalidated. Human assessment is not certification.
- Record details, confirmation dialogs and audit ID display improved. Existing database schema is unchanged.
- Verification: targeted SQLite API tests for rejection/retry and restricted download passed; JavaScript syntax check passed. Full suite did not finish within execution limit. PostgreSQL/Docker/browser regression not run for this update.

### Final display update 2
Audit targets resolve document/issue/file names while retaining IDs. File tables use repository labels and server-calculated download availability. Previous issue displays its revision. Working source clones and current files are distinguished; historical nonduplicate working files remain retained. Archive assessment shows the recorded decision rather than stale pending text. Read-only users do not receive unreleased file listings. Existing database schema and volume contents are unchanged. SQLite regression suite: 23 passed; JavaScript syntax checked. PostgreSQL/Docker and browser visual testing remain to be performed on deployment.

### Final integrity and migration update
- File lists verify accessible file bytes against stored SHA-256; inaccessible files show Not checked. This is integrity checking, not authenticity or PDF/A validation. Full checksum is in File details. Listing now reads accessible files, which may be costly for large repositories.
- Migration candidates remain historical evidence after transfer. Server-derived eligibility hides the transfer action for completed/stale candidates and while a revision is open. Migration history resolves old/new filenames and assessment. Duplicate transfer remains blocked server-side.
- Policy save refreshes the page; unsaved policy edits block workflow actions on that page. Revision policies are inherited; authorized reviewers may explicitly change them before release.
- Existing database schema is unchanged. For existing Docker data, reuse the original Compose project directory/name and both volumes. Back up first; do not use `docker compose down -v`.

### Policy and audit fix
- Existing revision creation inherits signature, protection and revision policies; signature evidence is issue-specific.
- Audit target resolution now includes issue records (including revision notices).
- New configurable permissions: `download_archive_master`, `download_signature`. A one-time upgrade grants these to Engineer and Reviewer; Viewer is not granted either. Review custom roles in Administration. Restricted access and lifecycle checks still apply.
- Integrity is shown as Unavailable when access is denied. Non-staff access is limited to released originals, viewing copies and explicitly permitted preservation files.
- Source clones are retained for provenance; this update does not change their physical storage or retirement policy.
