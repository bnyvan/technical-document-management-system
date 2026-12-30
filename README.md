# Technical Document Management System (TDMS) — v1.0.0

Technical Document Management System inspired by ISO 11442:2006. FastAPI, SQLAlchemy Core, PostgreSQL, private filesystem storage and a browser interface. Educational demonstration, not a certified or production-ready system.

## Quick start (Mac / Windows)

Install Docker Desktop. Stop previous TDMS containers occupying port 8001. Extract this folder, open a terminal in it, then run `docker compose up --build -d`. Visit http://127.0.0.1:8001. API documentation: http://127.0.0.1:8001/docs. New folder/project uses separate volumes by default. Do not run `docker compose down -v` on data you want to retain.

## Demo accounts

| Username | Initial password | Purpose |
|---|---|---|
| engineer | 123456 | Create, edit, submit, revise, prepare preservation evidence |
| reviewer | 123456 | Approve, release, verify evidence, authorize migration |
| viewer | 123456 | Read permitted released originals; no archive/signature download by default |
| admin | 123456 | Manage users and roles; not automatically an engineer/reviewer |

These public credentials are for localhost demonstration only. Copy `.env.example` to `.env` and replace all passwords before first startup for non-demo use. Existing custom credentials are not reset by changing environment variables; use Administration > Users > Edit. Passwords are salted scrypt hashes; opaque bearer sessions expire after eight hours and are revoked on logout. No MFA, TLS termination, rate limiting or production identity provider. Do not expose this app publicly. Backups contain sensitive data. Custom roles inherit configured permissions; changes affect all assigned users.

## Demonstration workflow

1. Engineer creates DWG-001, uploads sample A, submits for review.
2. Reviewer sets issue policy, approves/checks in original, verifies signature evidence if required, releases.
3. Engineer checks out and creates B, enters revision notice, uploads sample B and submits.
4. Reviewer approves/releases B; A becomes replaced/archived. Verify archive master candidates in dedicated management page.
5. Viewer sees permitted B original but not workspace clone or archive/signature evidence without separate permissions. Restricted policy can also deny originals. Migration preserves former original and transfers role to new file without changing revision index.

## Validation and limitations

- SHA-256 checks stored bytes against recorded digest. It is not proof of authorship, authenticity or resistance to an attacker who can change both storage and database.
- PDF/A: Ghostscript generates preservation candidates; no independent conformance validator (such as veraPDF) is integrated. A PDF/A filename or successful conversion does not establish ISO 19005 compliance. Human assessment is not format certification. CAD conversion is not implemented; use external conversion and manual evidence.
- Signature: stores signed evidence, metadata and human verification checklist. Does not validate cryptographic signatures, certificate chains, revocation, trusted timestamps or signer identity automatically. No legal validity claim.
- Retention records are informational; no automatic destruction or legal hold. Filesystem and DB transactions are not jointly atomic; backup/restore requires quiescent writers. No production disaster recovery guarantee.
- ISO-inspired design decisions (latest-only revision, one open revision, permission defaults) are application policies, not universal ISO requirements.

## Tests

Local: `python3 -m venv .venv`, activate it, `pip install -r requirements.txt`, `python -m pytest -q`. Default SQLite uses temporary databases. PostgreSQL: `bash scripts/test-postgres.sh` on Mac/Linux with Docker; creates isolated project and removes only its test containers/volumes. On Windows use Git Bash or CI. Never point `TDMS_TEST_DATABASE_URL` at live data; fixture drops tables in dedicated `tdms_test` database. Browser smoke: install `playwright` and `python -m playwright install chromium`, start a fresh disposable demo instance, then `python tests/browser/smoke.py`. It creates UI-TEST-001; do not run against real data. See docs/validation.md for actual results.

## Backup and restore

Mac/Linux: `bash scripts/backup.sh` from project root; `bash scripts/restore.sh backup-YYYYMMDD-HHMMSS --confirm-replace` replaces database and storage. Windows: existing PowerShell scripts in scripts/. Stop all other writers. Verify on disposable project first. Restore is destructive and not atomic across DB and filesystem; if failure occurs leave app stopped and recover. Never restore untrusted archives. Keep backup private. Scripts are supplied but Docker integration is not verified in the authoring environment.

See docs/architecture.md and docs/release-history.md (historical notes, superseded by this README).

## Portfolio context

This independent educational project explores technical document lifecycle management. Design and implementation were developed with AI assistance and iterative manual acceptance testing. It is not an official ISO implementation or a product of an employer. The sample documents are demonstration data only.

## Repository layout

- `backend/`: FastAPI routes, domain models, repositories and business services.
- `frontend/`: browser UI (HTML, CSS, JavaScript).
- `migrations/`: Alembic database migrations.
- `tests/`: API regression tests and browser smoke test.
- `scripts/`: isolated PostgreSQL testing and backup/restore utilities.
- `docs/`: architecture and validation notes.
- `samples/`: synthetic demonstration documents.
