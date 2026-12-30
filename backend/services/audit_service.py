from .common import now
from backend.database import transaction
from .authorization_service import require

def log(c, actor, action, target):
    c.execute('INSERT INTO audit(actor,action,target,created_at) VALUES (?,?,?,?)', (actor, action, target, now()))


def audit(role):
    with transaction() as c:
        require(c, role, 'read')
        rows=[dict(r) for r in c.execute('SELECT * FROM audit ORDER BY id DESC LIMIT 200')]
        def rev(n):
            out=''
            while n:
                n,r=divmod(n-1,26); out=chr(65+r)+out
            return out
        for row in rows:
            t=row['target']
            f=c.execute('SELECT f.name,f.role,i.revision,d.title,d.number FROM files f JOIN issues i ON i.id=f.issue_id JOIN documents d ON d.id=i.document_id WHERE f.id=?',(t,)).fetchone()
            i=f or c.execute('SELECT i.revision,d.title,d.number FROM issues i JOIN documents d ON d.id=i.document_id WHERE i.id=?',(t,)).fetchone()
            record=None if i else c.execute('SELECT r.kind,i.revision,d.title,d.number FROM issue_records r JOIN issues i ON i.id=r.issue_id JOIN documents d ON d.id=i.document_id WHERE r.id=?',(t,)).fetchone()
            i=i or record
            d=None if i else c.execute('SELECT title,number FROM documents WHERE id=?',(t,)).fetchone()
            row['target_label']=i['title']+'.'+rev(i['revision']) if i else d['title'] if d else t
            row['target_detail']=f['name']+' · '+f['role'].replace('_',' ') if f else record['kind'].replace('_',' ').title()+' · '+record['number'] if record else i['number'] if i else d['number'] if d else ''
        return rows
