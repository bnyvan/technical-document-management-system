from dataclasses import dataclass


@dataclass(frozen=True)
class Document:
    id: str
    number: str
    title: str
    author: str
    current_issue: str | None
    created_at: str
