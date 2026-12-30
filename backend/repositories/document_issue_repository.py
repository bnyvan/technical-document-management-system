from dataclasses import asdict
from backend.models.document_issue import DocumentIssue
from backend.models.enums import DocumentPhase, DocumentStatus, RevisionFlag
from .base import get


class DocumentIssueRepository:
    def get_required(self, connection, issue_id):
        return get(connection, 'issues', issue_id)

    def get_by_document_id(self, connection, document_id):
        rows = connection.execute(
            'SELECT * FROM issues WHERE document_id=? ORDER BY revision',
            (document_id,),
        )
        result = []
        for row in rows:
            data = dict(row)
            data['phase'] = DocumentPhase(data['phase'])
            data['status'] = DocumentStatus(data['status'])
            data['flag'] = RevisionFlag(data['flag']) if data['flag'] else None
            result.append(asdict(DocumentIssue(**data)))
        return result
