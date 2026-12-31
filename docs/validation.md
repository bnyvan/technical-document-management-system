
# TDMS v1.0.0 — Validation Report

## 1. Purpose

This document describes the validation strategy, automated regression testing, manual acceptance testing, and known limitations of the Technical Document Management System (TDMS) v1.0.0.

The project is inspired by ISO 11442:2006 and is intended as an educational software engineering portfolio implementation.

This report does not constitute ISO conformity certification, a formal security audit, or production readiness approval.

## 2. Validation Environment

| Component | Environment |
|---|---|
| Application version | 1.0.0 |
| Python | 3.12 |
| Backend | FastAPI |
| Database access | SQLAlchemy Core |
| Database migration | Alembic |
| Primary database | PostgreSQL 16 |
| Local test database | SQLite |
| Containerization | Docker Compose |
| Automated testing | Pytest |
| API testing | FastAPI TestClient |
| Continuous integration | GitHub Actions |
| Manual deployment | macOS and Windows |
| File integrity | SHA-256 |
| Preservation conversion | Ghostscript |

## 3. Automated Regression Testing

The regression suite is designed to validate backend behavior independently of the browser interface.

Tests are executed against both SQLite and PostgreSQL to identify database-specific behavior and regressions.

### 3.1 Test Execution

| Database | Execution method |
|---|---|
| SQLite | Local Pytest execution and GitHub Actions |
| PostgreSQL 16 | Isolated PostgreSQL test database and GitHub Actions |

GitHub Actions provides the authoritative execution results for each commit.

CI results:

https://github.com/bnyvan/technical-document-management-system/actions/workflows/tests.yml

Test counts and pass/fail results should be interpreted against the specific workflow run and commit being evaluated.

A successful regression run does not establish complete functional coverage or production readiness.

### 3.2 Functional Validation Scope

| ID | Validation area | Expected behavior |
|---|---|---|
| VAL-01 | Document registration | Documents receive a stable identity and initial revision |
| VAL-02 | Working file upload | Uploaded files are associated with the correct issue |
| VAL-03 | Lifecycle transitions | Only permitted phase and status transitions are accepted |
| VAL-04 | Approval | Approval requires the appropriate authorization and prerequisites |
| VAL-05 | Release | Only eligible approved issues can be released |
| VAL-06 | Revision eligibility | Revision starts from the current eligible released issue |
| VAL-07 | Controlled check-out | Revision uses a clone of the controlled original |
| VAL-08 | Concurrent revision | Multiple simultaneous open revisions of the same document are prevented |
| VAL-09 | Revision traceability | New revisions retain their previous issue and source references |
| VAL-10 | Supersession | Releasing a new revision marks the previous issue as replaced |
| VAL-11 | Original protection | Approved originals are not directly overwritten by revision operations |
| VAL-12 | File integrity | Modified stored bytes are detected through SHA-256 comparison |
| VAL-13 | Authentication | Protected operations require an authenticated session |
| VAL-14 | Authorization | Unauthorized operations are rejected by the backend |
| VAL-15 | Role management | Configurable role permissions are persisted |
| VAL-16 | User management | User status, role assignment and credential changes are controlled |
| VAL-17 | Replica management | Replica creation and assessment retain source traceability |
| VAL-18 | Archive master | Preservation evidence remains separate from the original |
| VAL-19 | Archive verification | Preservation assessment requires appropriate authorization |
| VAL-20 | Signature evidence | Signature evidence is associated with the relevant issue |
| VAL-21 | Original migration | Original status transfers without losing former-original traceability |
| VAL-22 | Policy inheritance | New revisions inherit applicable issue policies |
| VAL-23 | Restricted access | Protected downloads require the relevant permissions |
| VAL-24 | Retention | Preservation retention information is recorded |
| VAL-25 | Audit trail | Relevant operations generate traceable audit records |
| VAL-26 | Storage consistency | File and metadata operations handle supported failure scenarios |

These identifiers describe validation objectives, not a one-to-one mapping to individual Pytest functions.

## 4. Manual Acceptance Testing

Manual acceptance testing was performed using the browser application and synthetic engineering documents.

The following demonstration documents were used:

| Document | Title |
|---|---|
| DWG-001 | Assembly Drawing |
| DWG-002 | Component Drawing |
| SPEC-003 | Material Specification |

### 4.1 Document Lifecycle and Revision

The DWG-001 demonstration covers the creation, approval, release, revision and supersession of an engineering document.

Observed final state:

| Document | Revision | Phase | Status |
|---|---|---|---|
| DWG-001 | A | Archiving | Replaced |
| DWG-001 | B | Storage Active | Released |
| DWG-002 | A | Approval | In Review |
| SPEC-003 | A | Creation | In Preparation |

Revision B references Revision A as its previous issue.

Revision A remains available as a historical issue, while Revision B becomes the current released revision.

Evidence: application screenshots in `docs/screenshots/`.

### 4.2 Controlled Original Vault

Observed behavior:

- Approved originals for revisions A and B are listed in the Controlled Original Vault.
- Revision B retains its source-clone reference.
- Original and archive master files are represented separately.
- File integrity information is displayed.
- Revision operations are available for the current eligible released issue.

The interface distinguishes original files, source clones, signature evidence and archive masters.

### 4.3 Archive Master Management

Observed behavior:

- Archive master candidates are associated with their source originals.
- Revision A demonstrates a human-verified archive master.
- Revision B demonstrates a candidate pending verification.
- Retention information is displayed.
- Alternative preservation formats can be added.
- Independent PDF/A conformance is explicitly identified as not validated.

Human verification and file integrity verification are separate from independent format conformance validation.

### 4.4 Role-Based Access Control

The application provides configurable role definitions and user assignments.

Observed administration features:

- User registration.
- User editing.
- Role assignment.
- Configurable permission selection.
- Custom role creation.
- Separate document, lifecycle, vault, preservation and administration permissions.

The administration interface demonstrates configurable access control rather than a fixed set of hard-coded user roles.

UI visibility alone does not prove backend authorization. Protected API operations must also be covered by regression tests.

### 4.5 Signature Management

The demonstration associates signed evidence with the relevant document issue.

Signature evidence is stored separately from the controlled original.

The application supports evidence management and human verification, not cryptographic signature authentication.

### 4.6 Audit Trail

Observed audit records include:

- Document creation.
- Working file upload.
- Submission for review.
- Release.
- Superseded issue archiving.
- Retirement of duplicate working files.
- Automatic archive master candidate creation.
- Archive master verification.

Audit records identify the actor, action, target and timestamp.

### 4.7 Docker Deployment

Manual deployment was performed on macOS and Windows.

The Windows deployment demonstrated:

- Successful Docker image build.
- Successful PostgreSQL container startup.
- Healthy PostgreSQL service.
- Successful application container startup.
- Browser access through localhost port 8001.
- Access to interactive Swagger API documentation.

The deployment uses persistent volumes for database records and physical files.

## 5. Running the Regression Suite

### 5.1 SQLite

Create a Python virtual environment.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
```

The default test configuration uses temporary SQLite databases.

### 5.2 PostgreSQL

On macOS or Linux with Docker:

```bash
bash scripts/test-postgres.sh
```

Windows users may use Git Bash or GitHub Actions.

The PostgreSQL test environment must use an isolated database named `tdms_test`.

Never configure `TDMS_TEST_DATABASE_URL` to point to a live application database. Test fixtures may drop and recreate database tables.

### 5.3 Browser Smoke Test

Install Playwright:

```bash
python -m pip install playwright
python -m playwright install chromium
```

Start a fresh disposable demonstration instance, then run:

```bash
python tests/browser/smoke.py
```

The smoke test creates a demonstration document named UI-TEST-001.

Do not run it against production data or an existing dataset that must remain unchanged.

### 5.4 Continuous Integration

GitHub Actions runs the automated regression suite using:

- Ubuntu runners.
- Python 3.12.
- SQLite.
- PostgreSQL 16.
- Ghostscript.
- Pytest.

The SQLite and PostgreSQL jobs are executed independently.

A failed test causes the corresponding CI job to fail.

## 6. Integrity and Security Boundaries

### 6.1 SHA-256 Integrity Verification

SHA-256 compares stored file bytes with a previously recorded digest.

It can detect supported accidental corruption or unauthorized modification of stored bytes when the recorded digest remains trustworthy.

It does not independently establish:

- Document authorship.
- Signer identity.
- Legal authenticity.
- Resistance to an attacker capable of modifying both the file and its recorded digest.

### 6.2 Authentication

The application uses salted scrypt password hashes and opaque bearer sessions.

Sessions expire after eight hours and are revoked on logout.

The demonstration does not include:

- Multi-factor authentication.
- Production identity-provider integration.
- Rate limiting.
- TLS termination.
- Independent penetration testing.

The application should not be exposed publicly.

### 6.3 Authorization

Role-based permissions and issue policies are enforced through backend operations.

The project demonstrates configurable authorization but has not undergone a formal independent security audit.

### 6.4 Audit Logging

The audit trail provides application-level operational traceability.

It is not an independently certified, cryptographically immutable or tamper-proof audit system.

## 7. Preservation and Signature Limitations

### 7.1 PDF/A

Ghostscript is used to generate preservation candidates.

A successful conversion or a PDF/A filename does not establish ISO 19005 compliance.

An independent validator such as veraPDF is not integrated.

Human verification assesses suitability and retained information but is not formal PDF/A certification.

### 7.2 CAD Documents

Native CAD conversion and geometry validation are outside the current implementation scope.

External conversion and manually assessed preservation evidence may be used.

### 7.3 Digital Signatures

The application does not automatically validate:

- Cryptographic signatures.
- Certificate chains.
- Certificate revocation.
- Trusted timestamps.
- Signer identity.
- Legal validity.

Signature verification refers to the application's human evidence-assessment workflow.

### 7.4 Retention

Retention records are informational.

Automatic destruction, legal hold and regulatory retention enforcement are not implemented.

## 8. Backup and Recovery

Backup and restore scripts are provided for supported environments.

Database metadata and physical files must be backed up consistently.

Writers must be stopped or quiesced during backup and restore operations.

Restore operations are destructive and are not jointly atomic across database and filesystem storage.

Full Docker-based backup and restore integration requires further validation.

Backups may contain sensitive data and must remain private.

Never restore an untrusted backup archive.

## 9. ISO-Inspired Design Boundaries

The following behaviors are application-level design policies:

- Revision starts from the latest eligible released issue.
- Only one open revision is allowed per document.
- Releasing a new revision automatically supersedes the previous issue.
- Configurable role-based authorization.
- Separation of metadata and physical file storage.
- SHA-256 integrity verification.
- Specific retention and preservation workflows.

These implementation choices should not be interpreted as universal requirements mandated by ISO 11442:2006.

## 10. Remaining Validation

| Area | Status |
|---|---|
| Automated API regression | CI execution available |
| PostgreSQL-specific regression | CI execution available |
| Manual lifecycle demonstration | Observed |
| Manual Docker deployment | Observed |
| Manual browser acceptance testing | Observed |
| Full automated browser regression | Further validation required |
| Docker backup and restore integration | Further validation required |
| Independent PDF/A conformance | Not implemented |
| Cryptographic signature verification | Not implemented |
| Production security audit | Not performed |
| Load and performance testing | Not performed |
| Formal ISO conformity assessment | Not performed |

## 11. Conclusion

TDMS v1.0.0 demonstrates the translation of technical document management requirements into an implemented software system.

The project combines domain modeling, lifecycle validation, controlled revision management, physical file protection, configurable authorization, relational database integration, preservation workflows, REST API development and automated testing.

The implementation is suitable for educational demonstration and software engineering portfolio evaluation within its documented limitations.

It is not a certified or production-ready enterprise document management system.
