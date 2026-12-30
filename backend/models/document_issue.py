from dataclasses import dataclass
from .enums import DocumentPhase, DocumentStatus, RevisionFlag


@dataclass(frozen=True)
class DocumentIssue:
    id: str
    document_id: str
    revision: int
    previous_id: str | None
    author: str
    phase: DocumentPhase
    status: DocumentStatus
    flag: RevisionFlag | None
    created_at: str
