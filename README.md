
# Technical Document Management System (TDMS)

![Version](https://img.shields.io/badge/Version-1.0.0-blue)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Tests](https://github.com/bnyvan/technical-document-management-system/actions/workflows/tests.yml/badge.svg)

An ISO 11442:2006-inspired Technical Document Management System designed to manage engineering documents throughout their lifecycle, with controlled revision management, physical file protection, configurable access control, and long-term preservation workflows.

**Version:** 1.0.0  
**Project type:** Full-stack software engineering portfolio project  
**Status:** Educational implementation

---

## Overview

Engineering and manufacturing environments require more than conventional file storage. Technical documents must remain identifiable, traceable, controlled, and accessible throughout their lifecycle.

TDMS explores how technical document management requirements can be translated into a functional software system.

The application distinguishes between a document, its individual revisions, and its associated physical files. It implements lifecycle validation, controlled revision management, original file protection, configurable authorization, preservation workflows, and audit logging.

![TDMS Dashboard](docs/screenshots/dashboard.png)

## Table of Contents

- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Core Domain Model](#core-domain-model)
- [Document Lifecycle](#document-lifecycle)
- [Revision Management](#revision-management)
- [Controlled Original Vault](#controlled-original-vault)
- [Long-Term Preservation](#long-term-preservation)
- [Signature and Original Migration](#signature-and-original-migration)
- [Role-Based Access Control](#role-based-access-control)
- [Audit Trail](#audit-trail)
- [REST API Documentation](#rest-api-documentation)
- [Getting Started](#getting-started)
- [Demo Accounts](#demo-accounts)
- [Demonstration Workflow](#demonstration-workflow)
- [Automated Testing](#automated-testing)
- [Backup and Restore](#backup-and-restore)
- [Repository Structure](#repository-structure)
- [Documentation](#documentation)
- [Scope and Limitations](#scope-and-limitations)
- [Development Approach](#development-approach)
- [Author](#author)

## Key Features

| Module | Capabilities |
|---|---|
| Document Management | Document registration, search, sorting and revision tracking |
| Lifecycle Management | Controlled creation, review, approval, release and archiving |
| Revision Management | Source validation, controlled check-out and revision conflict prevention |
| Controlled Original Vault | Protected original snapshots and SHA-256 integrity verification |
| Replica Management | Clone creation and replica fidelity assessment |
| Archive Master Management | Preservation candidates, human verification and retention tracking |
| Signature Management | Signed evidence storage and human verification |
| Original Migration | Controlled transfer of original status with historical traceability |
| Authorization | Configurable roles, permissions and restricted file access |
| Audit Logging | Traceable document operations and administrative activity |
| REST API | Interactive OpenAPI documentation through Swagger UI |
| Automated Testing | SQLite and PostgreSQL regression testing |

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| API | REST, JSON, OpenAPI |
| Database | PostgreSQL 16 |
| Local test database | SQLite |
| Database access | SQLAlchemy Core, Psycopg |
| Database migration | Alembic |
| File storage | Private physical filesystem |
| File integrity | SHA-256 |
| Password hashing | Scrypt |
| Authentication | Opaque bearer sessions |
| Document conversion | Ghostscript |
| Testing | Pytest, FastAPI TestClient |
| Browser smoke testing | Playwright |
| Containerization | Docker, Docker Compose |
| Continuous integration | GitHub Actions |
| Version control | Git, GitHub |

## System Architecture

TDMS separates presentation, application logic, relational metadata and physical file storage.

```mermaid
flowchart TD
    U[User / Browser] --> F[Web Frontend]
    F -->|REST API / JSON| A[FastAPI Backend]

    A --> S[Business Services and Validation]

    S --> D[Document and Lifecycle Management]
    S --> R[Revision Management]
    S --> V[Vault and Preservation]
    S --> P[Authorization and Audit]

    D --> DB[(PostgreSQL)]
    R --> DB
    V --> DB
    P --> DB

    R --> FS[Private File Storage]
    V --> FS

    FS --> W[Working Files]
    FS --> O[Controlled Originals]
    FS --> M[Preservation Files]
    FS --> E[Signature Evidence]
```

### Architectural Principles

- Separate frontend presentation from backend business rules.
- Enforce lifecycle and authorization rules on the server.
- Store relational metadata separately from physical document files.
- Protect approved originals from direct modification.
- Maintain traceability between revisions and source files.
- Use database transactions for supported metadata operations.
- Preserve application data through persistent Docker volumes.

The architecture is designed for educational demonstration and extensibility, rather than production-scale enterprise deployment.

## Core Domain Model

```mermaid
erDiagram
    DOCUMENT ||--o{ DOCUMENT_ISSUE : contains
    DOCUMENT_ISSUE ||--o{ DOCUMENT_FILE : contains
    DOCUMENT_ISSUE ||--o{ DOCUMENT_RECORD : has
    ROLE ||--o{ USER : assigned_to
    ROLE ||--o{ ROLE_PERMISSION : grants
    USER ||--o{ AUDIT_LOG : generates
```

This diagram represents the conceptual domain model rather than the complete physical database schema.

| Entity | Responsibility |
|---|---|
| Document | Stable identity of a technical document |
| Document Issue | Individual revision and lifecycle state |
| Document File | Physical file and its associated role |
| Document Record | Supporting revision, policy and preservation information |
| User | Authenticated application identity |
| Role | Configurable collection of permissions |
| Permission | Authorized application operation |
| Audit Log | Traceable system activity |

The separation of Document, Document Issue and Document File allows the system to manage multiple revisions and multiple file representations without losing the identity of the technical document.

## Document Lifecycle

```mermaid
flowchart LR
    C[Creation] --> A[Approval]
    A -->|Reject initial issue| C
    A -->|Approve| R[Release]
    R --> S[Active Storage]

    S -->|Controlled check-out| V[New Revision]
    V --> A
    A -->|Reject revised issue| V

    S -->|Superseded| H[Historic Archive]
```

The system distinguishes lifecycle phases from document statuses.

| Phase | Representative status |
|---|---|
| Creation | In Preparation |
| Approval | In Review / Approved |
| Release | Released |
| Storage Active | Released |
| Revision | In Preparation |
| Archiving | Replaced / Withdrawn |

The diagram represents the supported lifecycle concept. Individual operations remain subject to backend authorization and validation rules.

### Document Register

The document register provides a searchable overview of technical documents.

![Document Register](docs/screenshots/documents.png)

## Revision Management

The revision workflow is designed to preserve the validity of the current released document while a new revision is being prepared.

```mermaid
sequenceDiagram
    participant E as Engineer
    participant T as TDMS
    participant V as Controlled Vault
    participant R as Reviewer

    E->>T: Request new revision
    T->>T: Validate source and permissions
    T->>V: Verify and clone original
    V-->>T: Working source clone
    T-->>E: New revision in preparation

    E->>T: Upload revised file
    E->>T: Submit for review

    R->>T: Approve revised issue
    T->>V: Check in approved original

    R->>T: Release new revision
    T->>T: Activate new issue
    T->>T: Archive superseded issue
```

### Revision Rules

- Revision starts from the current eligible released issue.
- The source must be a valid controlled original.
- Source integrity is checked.
- A working clone is created instead of directly modifying the original.
- Multiple simultaneous open revisions of the same document are prevented.
- The existing released issue remains valid during revision preparation.
- The new issue must satisfy applicable approval and release conditions.
- Releasing the new issue supersedes the previous released issue.

These are application-level policies inspired by technical document management principles.

### Current Released Revision

Revision B is the current released issue.

![Current Released Revision](docs/screenshots/document-lifecycle.png)

### Superseded Revision

Revision A remains traceable as a replaced historical issue.

![Superseded Revision](docs/screenshots/archived-revision.png)

## Controlled Original Vault

Approved originals are stored as protected, read-only filesystem snapshots.

The Controlled Original Vault supports:

- Controlled check-in and check-out.
- Working clone creation.
- SHA-256 integrity verification.
- Original and source-file traceability.
- Preservation of historical originals.
- Controlled original migration.

The original is not directly overwritten during a revision operation.

![Controlled Original Vault](docs/screenshots/controlled-vault.png)

### Replica Fidelity

The application supports the assessment of document replicas using the following conceptual categories:

| Category | Meaning |
|---|---|
| Clone | Exact reproduction |
| Equivalent | Equivalent for a defined purpose despite possible information loss |
| Essential | Retains essential information while some properties may be lost |

Replica assessment does not automatically establish semantic equivalence for arbitrary engineering or CAD formats.

## Long-Term Preservation

Archive masters are managed separately from working files and controlled originals.

The preservation workflow supports:

- Automatic PDF/A candidate generation through Ghostscript.
- External preservation evidence.
- Human verification and assessment.
- Candidate rejection.
- Alternative preservation formats.
- Source-file traceability.
- Retention period tracking.

A file can pass SHA-256 integrity verification while still requiring preservation suitability assessment.

### Verified Archive Master

![Verified Archive Master](docs/screenshots/archive-master-verified.png)

### Preservation Candidate

![Pending Archive Master](docs/screenshots/archive-master-pending.png)

Independent PDF/A conformance is not validated by the current implementation.

A successful conversion or PDF/A filename does not establish ISO 19005 compliance.

## Signature and Original Migration

### Signature Management

Signature evidence is stored separately from the controlled original.

The application supports evidence upload, associated metadata and human verification.

Signature requirements may be configured through issue policies.

The application does not perform cryptographic signature verification or establish legal validity.

### Original Migration

When an original file format must be replaced, the migration workflow supports controlled transfer of original status to a new file.

The previous original remains traceable.

Migration does not create a new document revision merely because the file representation changes.

Migration operations remain subject to authorization, source validation and applicable revision conditions.

## Role-Based Access Control

TDMS implements configurable role-based access control (RBAC).

```mermaid
flowchart LR
    U[User] --> R[Assigned Role]
    R --> P[Configured Permissions]
    P --> V[Backend Authorization]
    S[Issue Policy and State] --> V
    V --> D{Operation permitted?}
    D -->|Yes| A[Execute Operation]
    D -->|No| X[Reject Operation]
```

Administrators can manage users, create roles, assign roles and configure permissions without modifying application source code.

### Permission Groups

| Group | Representative permissions |
|---|---|
| Documents | Read, create, edit |
| Lifecycle | Submit, approve, reject, release, revise, cancel |
| Vault | Replica management |
| Preservation | Create and verify archive masters |
| Signature | Upload and verify signature evidence |
| Migration | Prepare and authorize migration |
| Access Control | Restricted access and protected downloads |
| Administration | Manage users and roles |

### Role Configuration

![Role-Based Access Control](docs/screenshots/rbac.png)

Permissions are enforced through backend operations, not solely through frontend button visibility.

Role permission changes affect all users assigned to that role.

## Audit Trail

The application records document operations and administrative activity to support traceability.

Audit records include:

- Actor.
- Action.
- Target.
- Timestamp.
- Supporting technical details where available.

Representative events include document creation, submission, approval, release, revision, archiving, preservation verification and administrative changes.

![Audit Logs](docs/screenshots/audit-logs.png)

The audit trail is an application-level traceability mechanism, not a certified tamper-proof audit system.

## REST API Documentation

Interactive API documentation is generated by FastAPI using OpenAPI.

When the application is running:

| Documentation | URL |
|---|---|
| Application | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| OpenAPI specification | http://127.0.0.1:8000/openapi.json |

### Representative API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/documents` | Retrieve documents |
| POST | `/api/documents` | Create a document |
| GET | `/api/documents/{id}/issues` | Retrieve document issues |
| GET | `/api/issues/{id}/files` | Retrieve issue files |
| POST | `/api/issues/{id}/transition/{action}` | Execute lifecycle transition |
| POST | `/api/issues/{id}/revise` | Create a revision |
| POST | `/api/issues/{id}/working-file` | Upload working file |
| GET | `/api/files/{id}/download` | Download an authorized file |
| POST | `/api/files/{id}/replica` | Create or assess a replica |
| GET | `/api/audit` | Retrieve audit records |
| POST | `/api/login` | Authenticate user |
| POST | `/api/logout` | Revoke current session |
| POST | `/api/admin/role-definitions` | Create role |
| PUT | `/api/admin/roles/{role}` | Replace role permissions |
| POST | `/api/files/{id}/transfer-original` | Transfer original status |
| POST | `/api/files/{id}/verify-archive` | Verify archive master |
| POST | `/api/files/{id}/verify-signature` | Verify signature evidence |

![Swagger API Documentation](docs/screenshots/swagger-api.png)

[Additional API endpoints](docs/screenshots/swagger-api-part-2.png)

## Getting Started

### Prerequisites

- Git.
- Docker Desktop or Docker Engine.
- Docker Compose.

The application has been manually deployed on macOS and Windows.

### 1. Clone the Repository

```bash
git clone https://github.com/bnyvan/technical-document-management-system.git
cd technical-document-management-system
```

Alternatively, extract the project archive and open a terminal in the project root.

### 2. Configure the Environment

The default configuration is intended for localhost demonstration.

For customized credentials, copy `.env.example` to `.env` before the first startup.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS / Linux:

```bash
cp .env.example .env
```

Replace default passwords as appropriate.

Never commit `.env`, personal credentials, application databases or private backups to Git.

### 3. Build and Start

Ensure port 8000 is available before starting the application.

Run:

```bash
docker compose up --build -d
```

### 4. Verify Container Status

```bash
docker compose ps
```

The PostgreSQL container should become healthy and the TDMS application container should be running.

### 5. Open the Application

Application:

http://127.0.0.1:8000

Swagger UI:

http://127.0.0.1:8000/docs

### 6. View Application Logs

```bash
docker compose logs -f tdms
```

### 7. Stop the Application

```bash
docker compose down
```

Database records and physical files are retained in persistent Docker volumes.

Do not run `docker compose down -v` on data that must be retained.

Different Docker Compose project names may create separate networks and persistent volumes.

## Demo Accounts

The application provides the following initial demonstration accounts.

| Username | Initial password | Purpose |
|---|---|---|
| engineer | 123456 | Create, edit, submit, revise and prepare preservation evidence |
| reviewer | 123456 | Approve, release, verify evidence and authorize migration |
| viewer | 123456 | Read permitted released originals |
| admin | 123456 | Manage users and roles |

These credentials are intentionally public and are for localhost demonstration only.

The admin role is not automatically granted engineering or reviewer permissions.

The viewer role does not have archive master or signature evidence download permissions by default.

### Authentication and Credential Management

- Passwords are stored as salted scrypt hashes.
- Authentication uses opaque bearer sessions.
- Sessions expire after eight hours.
- Logout revokes the current session.
- Existing custom credentials are not reset by changing environment variables.
- Existing users can be edited through Administration > Users > Edit.

The application does not provide MFA, production identity-provider integration, TLS termination or rate limiting.

Do not expose the demonstration application publicly.

## Demonstration Workflow

The repository includes synthetic engineering documents for demonstration.

| Document | Title |
|---|---|
| DWG-001 | Assembly Drawing |
| DWG-002 | Component Drawing |
| SPEC-003 | Material Specification |

### Example: Revision A to Revision B

1. Sign in as engineer.
2. Create document DWG-001.
3. Upload the Revision A working file.
4. Submit Revision A for review.
5. Sign in as reviewer.
6. Configure the applicable issue policy.
7. Approve and check in the original.
8. Verify signature evidence if required.
9. Release Revision A.
10. Sign in as engineer.
11. Check out the current original and create Revision B.
12. Enter the revision notice and upload the revised file.
13. Submit Revision B for review.
14. Sign in as reviewer.
15. Approve and release Revision B.
16. Verify that Revision A is replaced and archived.
17. Review archive master candidates in Archive Master Management.
18. Sign in as viewer and verify permitted access.

Expected final state:

| Revision | Phase | Status |
|---|---|---|
| A | Archiving | Replaced |
| B | Storage Active | Released |

The viewer can access permitted released originals but cannot access workspace clones, archive masters or signature evidence without the relevant permissions.

Restricted issue policies may also deny original-file access.

## Automated Testing

The project includes automated regression testing for backend operations.

GitHub Actions executes independent SQLite and PostgreSQL 16 test jobs.

### Continuous Integration

[View GitHub Actions test results](https://github.com/bnyvan/technical-document-management-system/actions/workflows/tests.yml)

The regression validation scope includes:

- Document registration and lifecycle transitions.
- Invalid operation prevention.
- Revision eligibility and concurrency.
- Authentication and authorization.
- Role and permission management.
- Physical file upload and download.
- SHA-256 integrity verification.
- Archive master and retention workflows.
- Signature evidence separation.
- Original migration.
- Revision policy inheritance.
- Restricted file access.
- Audit behavior.

### Run SQLite Tests Locally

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

### Run PostgreSQL Tests

macOS / Linux:

```bash
bash scripts/test-postgres.sh
```

Windows users may use Git Bash or GitHub Actions.

The script creates an isolated PostgreSQL test environment.

Never point `TDMS_TEST_DATABASE_URL` at a live application database. Test fixtures may drop and recreate tables in the dedicated `tdms_test` database.

### Browser Smoke Test

Install Playwright:

```bash
python -m pip install playwright
python -m playwright install chromium
```

Start a fresh disposable demonstration instance, then run:

```bash
python tests/browser/smoke.py
```

The smoke test creates a document named UI-TEST-001.

Do not run it against real data.

See the [Validation Report](docs/validation.md) for validation scope, observed results and remaining limitations.

## Backup and Restore

Backup and restore utilities are provided in the `scripts/` directory.

### macOS / Linux

Create a backup:

```bash
bash scripts/backup.sh
```

Restore a backup:

```bash
bash scripts/restore.sh backup-YYYYMMDD-HHMMSS --confirm-replace
```

### Windows

Use the supplied PowerShell backup and restore scripts in `scripts/`.

### Important Considerations

- Stop or quiesce other writers.
- Test recovery on a disposable project first.
- Restore operations replace database and file storage data.
- Database and filesystem restore operations are not jointly atomic.
- If restore fails, leave the application stopped and recover.
- Never restore untrusted archives.
- Keep backups private.

Full Docker backup and restore integration requires further validation.

## Repository Structure

```text
technical-document-management-system/
├── .github/
│   └── workflows/
│       └── tests.yml
├── backend/
├── frontend/
├── migrations/
├── tests/
│   └── browser/
├── scripts/
├── samples/
├── docs/
│   ├── screenshots/
│   ├── architecture.md
│   ├── validation.md
│   └── release-history.md
├── .dockerignore
├── .env.example
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

| Directory | Responsibility |
|---|---|
| `backend/` | API routes, domain models, repositories and business services |
| `frontend/` | Browser interface |
| `migrations/` | Alembic database migrations |
| `tests/` | Automated API regression tests and browser smoke test |
| `scripts/` | PostgreSQL testing and backup/restore utilities |
| `samples/` | Synthetic demonstration documents |
| `docs/` | Architecture, validation and release documentation |
| `.github/workflows/` | Continuous integration configuration |

## Documentation

- [System Architecture](docs/architecture.md)
- [Validation Report](docs/validation.md)
- [Release History](docs/release-history.md)
- [Application Screenshots](docs/screenshots/)
- [GitHub Actions](https://github.com/bnyvan/technical-document-management-system/actions)

Historical release notes describe earlier development stages and may be superseded by this README.

## Scope and Limitations

TDMS is an educational implementation inspired by ISO 11442:2006.

It is not an ISO-certified, security-certified or production-ready enterprise document management system.

### File Integrity

SHA-256 compares stored bytes with the recorded digest.

It does not establish authorship, authenticity or resistance to an attacker who can modify both storage and database records.

### PDF/A Preservation

Ghostscript generates preservation candidates.

An independent conformance validator such as veraPDF is not integrated.

Human assessment is not format certification.

Native CAD conversion is not implemented.

### Signature Verification

The application stores signed evidence, metadata and human verification records.

It does not automatically validate cryptographic signatures, certificate chains, revocation, trusted timestamps or signer identity.

No legal validity claim is made.

### Retention

Retention records are informational.

Automatic destruction, legal hold and regulatory retention enforcement are not implemented.

### Storage and Recovery

Filesystem and database transactions are not jointly atomic.

Backup and restore require quiescent writers.

No production disaster recovery guarantee is provided.

### Security and Testing

Production security auditing, penetration testing, load testing, comprehensive automated browser regression and deployment hardening are outside the current release scope.

### ISO-Inspired Application Policies

Latest-only revision, one open revision per document, automatic supersession and default permission assignments are application design decisions.

They are not presented as universal requirements mandated by ISO 11442:2006.

## Development Approach

This project explores the translation of technical documentation requirements into a functional software system.

The development process included:

- Requirements analysis.
- Technical standard interpretation.
- Domain modeling.
- Object-oriented design.
- System architecture design.
- Business rule definition.
- REST API implementation.
- Relational database integration.
- Controlled physical file storage.
- Authorization and integrity controls.
- Iterative manual acceptance testing.
- Automated regression testing.
- Containerized deployment.
- Continuous integration.

Design and implementation were developed with AI-assisted coding, iterative design decisions, manual testing and automated validation.

The project is an independent educational portfolio implementation, not an official ISO implementation or a product of an employer.

All sample documents are synthetic demonstration data.

## Author

**Britney Van Bich Nhi**

Computer Science graduate - York University

GitHub: [bnyvan](https://github.com/bnyvan)

---

Technical Document Management System — v1.0.0
