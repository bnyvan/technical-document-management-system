from backend.database import transaction, lock_document
from backend.exceptions import guard, NotFoundError
from backend.repositories.base import get
from .authorization_service import require
from .common import now, uid
from .audit_service import log
from .vault_service import add_file, verified, original

def revise(id: str, role):
    with transaction() as c:
        require(c, role, 'revise')
        i = get(c, 'issues', id)
        lock_document(c, i['document_id'])
        i = get(c, 'issues', id)
        d = get(c, 'documents', i['document_id'])
        guard(d['current_issue'] == id and i['status'] == 'released' and (i['phase'] == 'storage_active'), 'Latest released active issue required')
        guard(not c.execute("SELECT 1 FROM issues WHERE document_id=? AND status IN ('in_preparation','in_review','approved')", (d['id'],)).fetchone(), 'An open revision already exists')
        from .policy_service import protection
        protection(c,id,role)
        f = original(c, id)
        content = verified(f)
        n = uid()
        rev = c.execute('SELECT MAX(revision) FROM issues WHERE document_id=?', (d['id'],)).fetchone()[0] + 1
        c.execute('INSERT INTO issues VALUES (?,?,?,?,?,?,?,?,?)', (n, d['id'], rev, id, role, 'revision', 'in_preparation', None, now()))
        from .policy_service import latest, record
        record(c,n,'revision_notice_draft','Draft — complete before submission',role)
        for kind in ('signature_policy','protection_policy','revision_policy'):
            policy=latest(c,id,kind)
            if policy: record(c,n,kind,policy['details'],role)
        clone = add_file(c, n, f['name'], 'working', content, f['id'])
        guard(get(c, 'files', clone)['checksum'] == f['checksum'], 'Clone verification failed')
        c.execute("UPDATE issues SET flag='under_revision' WHERE id=?", (id,))
        log(c, role, 'checkout_clone', clone)
        log(c, role, 'revise', n)
        return {'issue_id': n}
