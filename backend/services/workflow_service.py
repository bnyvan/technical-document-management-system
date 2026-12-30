from backend.database import transaction, lock_document
from backend.exceptions import guard, NotFoundError
from backend.repositories.base import get
from .authorization_service import require
from .common import now, uid
from .policy_service import latest, release_guard, request_archive
from .audit_service import log
from .vault_service import add_file, verified, original
from .archive_service import retire_redundant_working, archive_replaced

def transition(id: str, action: str, role):
    with transaction() as c:
        if action not in ('submit', 'approve', 'reject', 'release', 'cancel'):
            raise NotFoundError('Unknown action')
        require(c, role, action)
        i = get(c, 'issues', id)
        lock_document(c, i['document_id'])
        i = get(c, 'issues', id)
        d = get(c, 'documents', i['document_id'])
        s = i['status']
        if action in ('approve','reject','release'):
            from .policy_service import protection
            protection(c,id,role)
        if action in ('submit','cancel'): guard(i['author'] == role, 'Only draft owner may perform this action')
        if action == 'submit':
            guard(s == 'in_preparation', 'Draft required')
            guard(c.execute("SELECT 1 FROM files WHERE issue_id=? AND role='working'", (id,)).fetchone(), 'Working file required')
            if i['previous_id']:
                notice=latest(c,id,'revision_notice')
                guard(notice is not None and notice['details'].strip(),'Revision notice required before submission')
                policy=latest(c,id,'revision_policy')
                if policy and policy['details']=='formal':
                    import json
                    try: fields=json.loads(notice['details'])
                    except ValueError: fields={}
                    guard(isinstance(fields,dict) and all(isinstance(fields.get(k),str) and fields[k].strip() for k in ('change','location','impact','effective')),'Formal revision requires change, location, impact and effective timing')
            phase, status = ('approval', 'in_review')
        elif action == 'reject':
            guard(s == 'in_review', 'Review required')
            phase, status = ('revision' if i['previous_id'] else 'creation', 'in_preparation')
        elif action == 'approve':
            guard(s == 'in_review', 'Review required')
            f = c.execute("SELECT * FROM files WHERE issue_id=? AND role='working' ORDER BY created_at DESC, id DESC LIMIT 1", (id,)).fetchone()
            guard(f is not None, 'Working file required')
            add_file(c, id, f['name'], 'original', verified(f), f['id'])
            phase, status = ('approval', 'approved')
            log(c, role, 'check_in_original', id)
        elif action == 'release':
            guard(s == 'approved', 'Approval required')
            release_guard(c,id)
            approved = original(c, id)
            request_archive(c,id,role)
            retire_redundant_working(c, id, approved, role)
            guard(d['current_issue'] == i['previous_id'], 'Revision source no longer current')
            phase, status = ('storage_active', 'released')
            if i['previous_id']:
                archive_replaced(c, i['previous_id'], role)
            c.execute('UPDATE documents SET current_issue=? WHERE id=?', (id, d['id']))
        else:
            guard(s in ('in_preparation', 'in_review') and i['previous_id'] is not None, 'Only unapproved revisions can be cancelled')
            phase, status = ('archiving', 'withdrawn')
            c.execute('UPDATE issues SET flag=NULL WHERE id=?', (i['previous_id'],))
        c.execute('UPDATE issues SET phase=?,status=? WHERE id=?', (phase, status, id))
        log(c, role, action, id)
        return {'phase': phase, 'status': status}
