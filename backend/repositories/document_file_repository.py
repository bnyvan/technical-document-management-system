from dataclasses import asdict
from backend.models.document_file import DocumentFile
from .base import get


class DocumentFileRepository:
    def get_required(self, connection, file_id):
        return get(connection, 'files', file_id)

    def get_by_issue_id(self, connection, issue_id):
        rows = connection.execute(
            'SELECT id,issue_id,name,role,checksum,source_id,created_at,storage_path '
            'FROM files WHERE issue_id=? AND id NOT IN (SELECT file_id FROM retired_working_files)', (issue_id,),
        )
        return [asdict(DocumentFile(**dict(row))) for row in rows]
