from dataclasses import asdict
from backend.models.document import Document
from .base import get


class DocumentRepository:
    def get_required(self, connection, document_id):
        return get(connection, 'documents', document_id)

    def get_all(self, connection):
        return [asdict(Document(**dict(row))) for row in connection.execute(
            'SELECT * FROM documents ORDER BY number'
        )]
