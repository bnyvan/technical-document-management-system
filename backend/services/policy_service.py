"""Issue policy controls; preservation requests never imply verified archival suitability."""
from .common import now, uid
from .audit_service import log
from backend.exceptions import guard
from .authorization_service import require
from datetime import datetime, timezone

def record(c, issue, kind, details, actor):
    c.execute('INSERT INTO issue_records VALUES (?,?,?,?,?,?)',(uid(),issue,kind,details,actor,now()))

def latest(c, issue, kind):
    return c.execute('SELECT * FROM issue_records WHERE issue_id=? AND kind=? ORDER BY created_at DESC,id DESC LIMIT 1',(issue,kind)).fetchone()

def protection(c, issue, user):
    r=latest(c,issue,'protection_policy')
    if r and r['details']=='restricted': require(c,user,'restricted_access')

def release_guard(c, issue):
    r=latest(c,issue,'signature_policy')
    if r and r['details']=='required':
        from .vault_service import verified
        r=latest(c,issue,'signature_verified')
        guard(r is not None,'Signature evidence must be verified')
        f=c.execute("SELECT * FROM files WHERE issue_id=? AND role='signature' AND id=?",(issue,r['details'].split(': ',1)[0])).fetchone()
        guard(f is not None,'Signature evidence required before release')
        verified(f)
        guard(not c.execute("SELECT 1 FROM issue_records WHERE issue_id=? AND kind='signature_rejected' AND details LIKE ? AND created_at>=?",(issue,f['id']+':%',r['created_at'])).fetchone(),'Signature evidence rejected')

def request_archive(c, issue, actor):
    if not latest(c,issue,'archive_request'):
        record(c,issue,'archive_request','Pending archival preparation and verification',actor)
        log(c,actor,'archive_requested',issue)
        from .vault_service import original, verified, add_file
        from .conversion_service import pdfa
        from backend.exceptions import ConflictError
        import os
        from datetime import timedelta
        if c.execute("SELECT 1 FROM files WHERE issue_id=? AND role='archive_master'",(issue,)).fetchone(): return
        source=original(c,issue); content=verified(source)
        if not content.startswith(b'%PDF-'):
            record(c,issue,'archive_manual_required','Unsupported or unvalidated archival format',actor); return
        try: output=pdfa(content)
        except ConflictError as exc:
            record(c,issue,'archive_manual_required',str(exc),actor); return
        f=add_file(c,issue,source['name'].rsplit('.',1)[0]+'_PDFA.pdf','archive_master',output,source['id'])
        record(c,issue,'archive_master',f+': Automatic PDF/A candidate; fidelity pending assessment',actor)
        days=int(os.environ.get('TDMS_RETENTION_DAYS','3650'))
        record(c,issue,'retention_date',f+': '+(datetime.now(timezone.utc).date()+timedelta(days=days)).isoformat(),actor)
        log(c,actor,'archive_auto_created',f)

def retention_state(value):
    try: return 'due_for_review' if datetime.fromisoformat(value).date() <= datetime.now(timezone.utc).date() else 'retained'
    except ValueError: return 'unscheduled'
