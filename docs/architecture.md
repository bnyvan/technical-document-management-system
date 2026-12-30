# Architecture and traceability

```mermaid
flowchart TD
 UI[Browser] --> API[FastAPI]
 API --> AUTH[Authentication and RBAC]
 API --> S[Workflow / Revision / Vault / Archive services]
 S --> R[Repositories and SQLAlchemy Core]
 R --> DB[(PostgreSQL)]
 S --> FS[Physical workspace and vault]
```

```mermaid
erDiagram
 DOCUMENTS ||--|{ ISSUES : contains
 ISSUES ||--o{ FILES : contains
 FILES ||--o| RETIRED_WORKING_FILES : retirement
 USERS ||--o{ USER_ROLES : assigned
 USERS ||--o{ SESSIONS : authenticates
```

ISO 11442:2006: §4.2 controlled originals; §5.7 revision based on original clone; §5.8 archiving; §6 lifecycle status; §8 authorization. Latest-only revision, SHA-256, one open revision and duplicate working-file retirement are local design policies. PDF/A candidate conversion, human replica assessment, original migration, signature evidence and file-access policy are implemented as demonstration workflows. Independent PDF/A conformance and cryptographic signature validation are not implemented. This is not a compliance certification.
