from backend.database import transaction
from backend.exceptions import guard, NotFoundError
from backend.repositories.base import get
from .authorization_service import require
from .common import now, uid
from .audit_service import log
from .vault_service import add_file, verified, original
from backend.schemas.inputs import DocumentInput
from backend.repositories.document_repository import DocumentRepository
from backend.repositories.document_issue_repository import DocumentIssueRepository
from backend.repositories.document_file_repository import DocumentFileRepository

def documents(role):
    with transaction() as c:
        require(c, role, 'read')
        return DocumentRepository().get_all(c)


def create(data: DocumentInput, role):
    with transaction() as c:
        require(c, role, 'create')
        guard(not c.execute('SELECT 1 FROM documents WHERE number=?', (data.number,)).fetchone(), 'Duplicate document number')
        d, i = (uid(), uid())
        c.execute('INSERT INTO documents VALUES (?,?,?,?,?,?)', (d, data.number, data.title, role, None, now()))
        c.execute('INSERT INTO issues VALUES (?,?,?,?,?,?,?,?,?)', (i, d, 1, None, role, 'creation', 'in_preparation', None, now()))
        log(c, role, 'create', d)
        return {'id': d, 'issue_id': i}


def issues(id: str, role):
    with transaction() as c:
        require(c, role, 'read')
        get(c, 'documents', id)
        return DocumentIssueRepository().get_by_document_id(c, id)


def files(id: str, role):
    with transaction() as c:
        require(c, role, 'read')
        issue=get(c,'issues',id)
        from .vault_service import check_download
        from .authorization_service import effective
        from .policy_service import protection
        from backend.exceptions import TDMSError
        if issue['status'] in ('in_preparation','in_review','approved') and not any(p in effective(c,role) for p in ('edit','approve','revise','upload_signature','verify_signature','create_archive_master','verify_archive_master','prepare_migration','authorize_migration')):
            return []
        rows=DocumentFileRepository().get_by_issue_id(c,id)
        current = next((f for f in rows if f['role']=='original'), None)
        open_revision = c.execute("SELECT 1 FROM issues WHERE document_id=? AND status IN ('in_preparation','in_review','approved')", (issue['document_id'],)).fetchone()
        transfers = list(c.execute("SELECT * FROM issue_records WHERE issue_id=? AND kind='original_transfer'", (id,)))
        for f in rows:
            try:
                check_download(c,f,issue,role)
                f['can_download']=True
            except TDMSError:
                f['can_download']=False
            f['integrity_status']='not_checked' if f['can_download'] else 'unavailable'
            if f['can_download']:
                try:
                    verified(f)
                    f['integrity_status']='verified'
                except TDMSError:
                    f['integrity_status']='failed'
            if f['role']=='migration_candidate':
                transferred=any(r['details'].endswith('; candidate '+f['id']) for r in transfers)
                valid=bool(current and current['id']==f['source_id'])
                f['migration_state']='transferred' if transferred else 'pending' if valid else 'superseded'
                f['can_transfer']=bool(valid and not transferred and not open_revision and issue['status'] in ('released','replaced') and 'authorize_migration' in effective(c,role))
                try: protection(c,id,role)
                except TDMSError: f['can_transfer']=False
            if f['role']=='working':
                source=c.execute('SELECT issue_id FROM files WHERE id=?',(f['source_id'],)).fetchone() if f['source_id'] else None
                f['working_kind']='source_clone' if source and source['issue_id']!=id else 'working'
        working=[f for f in rows if f['role']=='working']
        if working and issue['status'] in ('in_preparation','in_review','approved'):
            max(working,key=lambda f:(f['created_at'],f['id']))['is_current_working']=True
        return rows
