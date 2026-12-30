"""Private filesystem storage. Paths are derived from server-generated UUIDs."""
import hashlib
from pathlib import Path
from uuid import UUID

from backend import database
from backend.exceptions import guard


def path_for(file_id: str, role: str) -> Path:
    folder = {"working": "workspace", "original": "vault", "viewing_copy": "replicas", "former_original": "vault", "archive_master": "archive", "signature": "signatures", "migration_candidate": "migration"}[role]
    return database.DB.parent / folder / str(UUID(file_id))


def write(file_id: str, role: str, content: bytes) -> Path:
    path = path_for(file_id, role)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation: never overwrite an existing snapshot.
    with path.open("xb") as stream:
        stream.write(content)
    if role != "working":
        path.chmod(0o400)
    return path


def read(file_id: str, role: str, checksum: str) -> bytes:
    try:
        content = path_for(file_id, role).read_bytes()
    except OSError:
        guard(False, "Stored file missing or unreadable")
    guard(hashlib.sha256(content).hexdigest() == checksum,
          "File integrity verification failed")
    return content
