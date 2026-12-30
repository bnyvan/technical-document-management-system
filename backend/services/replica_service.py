import base64, binascii
from backend.database import transaction, lock_document
from backend.exceptions import guard
from backend.repositories.base import get
from .authorization_service import require
from .common import now
from .audit_service import log
from .vault_service import add_file, verified
from backend.schemas.inputs import ReplicaInput

def replica(id: str, data: ReplicaInput, role):
    with transaction() as c:
        require(c, role, 'replica')
        f = get(c, 'files', id)
        issue = get(c, 'issues', f['issue_id'])
        lock_document(c, issue['document_id'])
        guard(f['role'] == 'original', 'Original source required')
        from .policy_service import protection
        protection(c,issue['id'],role)
        content = verified(f)
        guard(data.fidelity in ('clone','equivalent','essential'), 'Unknown fidelity')
        if data.fidelity != 'clone':
            require(c, role, 'approve')
            guard(data.purpose.strip() and data.assessment.strip(), 'Purpose and human assessment required')
            try: content = base64.b64decode(data.content or '', validate=True)
            except (ValueError,binascii.Error): guard(False,'Invalid base64')
            guard(0 < len(content) <= 10*1024*1024, 'Invalid file size')
        n = add_file(c, f['issue_id'], f['name'] if data.fidelity=='clone' else data.name, 'viewing_copy', content, id)
        c.execute('INSERT INTO replica_assessments VALUES (?,?,?,?,?,?)',(n,data.fidelity,data.purpose,data.assessment or 'Byte-identical copy',role,now()))
        log(c, role, 'replica_'+data.fidelity, n)
        return {'id': n}
