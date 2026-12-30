from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentFile:
    id: str
    issue_id: str
    name: str
    role: str
    checksum: str
    source_id: str | None
    created_at: str
    storage_path: str
