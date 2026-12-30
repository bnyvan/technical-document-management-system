"""Controlled preservation actions; human assessment is required for format transfer."""
import base64, binascii
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from backend.api.auth_routes import identity
from backend.database import transaction, lock_document
from backend.repositories.base import get
from backend.services.authorization_service import require
from backend.services.vault_service import add_file, original, verified
from backend.services.audit_service import log
from backend.services.common import uid, now
from backend.exceptions import guard
from backend.services.policy_service import record, protection
from datetime import date

router = APIRouter(prefix='/api')

class Evidence(BaseModel):
    kind: str
    name: str = Field(min_length=1,max_length=255)
    content: str = ""
    method: str = "manual"
    retention: str = Field(default="Company policy", min_length=1,max_length=200)
    fidelity: str = "equivalent"
    assessment: str = Field(min_length=1,max_length=4000)
    signature_metadata: dict | None = None
    alternative: bool = False

@router.post('/issues/{id}/preservation', status_code=201)
def preserve(id: str, data: Evidence, user=Depends(identity)):
    with transaction() as c:
        require(c,user,{'archive_master':'create_archive_master','signature':'upload_signature','migration_candidate':'prepare_migration'}.get(data.kind,'create_archive_master'))
        issue=get(c,'issues',id)
        lock_document(c,issue['document_id'])
        issue=get(c,'issues',id)
        guard(issue['status'] in ('approved','released','replaced'), 'Approved issue required')
        protection(c,id,user)
        if data.kind=='signature': guard(issue['status']=='approved','Signature upload requires approved, unreleased issue')
        source=original(c,id)
        guard(data.kind in ('archive_master','signature','migration_candidate'),'Unknown evidence type')
        guard(data.assessment.strip(),'Assessment required')
        guard(data.method in ("manual","internal_copy","pdfa"), "Unknown method")
        guard(data.fidelity in ("clone","equivalent","essential"), "Unknown fidelity")
        if data.method == "pdfa":
            guard(data.kind=="archive_master" and data.fidelity!="clone","PDF/A conversion requires non-clone assessment")
            from backend.services.conversion_service import pdfa
            content=pdfa(verified(source)); name=source["name"].rsplit(".",1)[0]+"_PDFA.pdf"
        elif data.method == "internal_copy":
            guard(data.kind == "archive_master", "Internal copy only for archive master")
            content=verified(source)
            name=source["name"]
        else:
            name=data.name
            try: content=base64.b64decode(data.content,validate=True)
            except (ValueError,binascii.Error): guard(False,'Invalid base64')
        guard(0<len(content)<=10*1024*1024,'Invalid file size')
        if data.kind == "archive_master" and data.fidelity == "clone":
            guard(content == verified(source), "Clone must match source bytes")
        if data.kind=='signature':
            meta=data.signature_metadata or {}
            guard(meta.get('party') in ('customer','authority') and meta.get('medium') in ('paper','electronic'),'Approval party and medium required')
            for k in ('organization','signatory','date'):
                guard(isinstance(meta.get(k),str) and meta[k].strip(),f'Signature {k} required')
            try: date.fromisoformat(meta['date'])
            except (ValueError,TypeError): guard(False,'Invalid approval date')
            if meta['medium']=='paper': guard(isinstance(meta.get('location'),str) and meta['location'].strip(),'Physical location required')
            else: meta['location']=''
            from backend.services.vault_service import digest
            guard(not any(x['checksum']==digest(content) for x in c.execute("SELECT * FROM files WHERE issue_id=? AND role='signature'",(id,))), 'Identical signature evidence already exists')
        if data.kind=='archive_master':
            from backend.services.vault_service import digest
            existing=[x for x in c.execute("SELECT * FROM files WHERE issue_id=? AND role='archive_master'",(id,)) if not c.execute("SELECT 1 FROM issue_records WHERE issue_id=? AND kind='archive_rejected' AND details LIKE ?",(id,x['id']+':%')).fetchone()]
            guard(not any(x['checksum']==digest(content) for x in existing),'Identical archive master already exists')
            if existing:
                require(c,user,'verify_archive_master')
                guard(data.alternative and data.assessment.strip(),'Alternative preservation format requires explicit justification')
                from pathlib import Path
                # PDF/A and ordinary PDF share an extension; do not treat a filename as proof of format.
                guard(not any(Path(x['name']).suffix.lower()==Path(name).suffix.lower() for x in existing),'Archive format already represented; use a controlled replacement procedure')
            if data.retention!='Company policy':
                try: date.fromisoformat(data.retention)
                except ValueError: guard(False,'Valid retention date required')
        f=add_file(c,id,name,data.kind,content,source['id'])
        if data.kind=='signature':
            import json
            record(c,id,'signature_metadata',f+': '+json.dumps(meta),user)
        c.execute('INSERT INTO issue_records VALUES (?,?,?,?,?,?)',(uid(),id,data.kind,f'{f}: {data.assessment}; method={data.method}; retention={data.retention}; fidelity={data.fidelity}; pending verification' if data.kind=='archive_master' else f'{f}: {data.assessment}',user,now()))
        if data.kind=='archive_master':
            try: date.fromisoformat(data.retention); record(c,id,'retention_date',f+': '+data.retention,user)
            except ValueError:
                if data.retention=='Company policy':
                    import os
                    from datetime import timedelta
                    record(c,id,'retention_date',f+': '+(date.today()+timedelta(days=int(os.environ.get('TDMS_RETENTION_DAYS','3650')))).isoformat(),user)
        log(c,user,data.kind,f)
        return {'id':f}

@router.post('/files/{id}/transfer-original')
def transfer(id: str,user=Depends(identity)):
    with transaction() as c:
        require(c,user,'authorize_migration')
        candidate=get(c,'files',id)
        issue=get(c,'issues',candidate['issue_id'])
        lock_document(c,issue['document_id'])
        candidate=get(c,'files',id)
        issue=get(c,'issues',candidate['issue_id'])
        protection(c,issue['id'],user)
        guard(candidate['role']=='migration_candidate','Migration candidate required')
        guard(issue['status'] in ('released','replaced'),'Released or replaced issue required')
        guard(not c.execute("SELECT 1 FROM issues WHERE document_id=? AND status IN ('in_preparation','in_review','approved')",(issue['document_id'],)).fetchone(),'Open revision prevents transfer')
        guard(not any(r['details'].endswith('; candidate '+id) for r in c.execute("SELECT details FROM issue_records WHERE issue_id=? AND kind='original_transfer'",(issue['id'],))), 'Candidate already transferred')
        old=original(c,issue['id'])
        guard(candidate['source_id']==old['id'],'Candidate source is no longer original')
        content=verified(candidate)
        # Keep old bytes in the same vault directory, with a historical role.
        c.execute("UPDATE files SET role='former_original' WHERE id=?",(old['id'],))
        new=add_file(c,issue['id'],candidate['name'],'original',content,old['id'])
        log(c,user,'transfer_original',new)
        c.execute('INSERT INTO issue_records VALUES (?,?,?,?,?,?)',(uid(),issue['id'],'original_transfer',f'{old["id"]} -> {new}; candidate {id}',user,now()))
        return {'id':new}

@router.post('/files/{id}/verify-archive')
def verify_archive(id: str, data: dict, user=Depends(identity)):
    with transaction() as c:
        require(c,user,'verify_archive_master')
        f=get(c,'files',id)
        issue=get(c,'issues',f['issue_id'])
        lock_document(c,issue['document_id'])
        protection(c,issue['id'],user)
        guard(f['role']=='archive_master','Archive master required')
        verified(f)
        assessment=str(data.get('assessment','')).strip()
        guard(0<len(assessment)<=4000,'Verification assessment required')
        decision=data.get('decision','verify')
        guard(decision in ('verify','reject'),'Invalid decision')
        guard(not c.execute("SELECT 1 FROM issue_records WHERE issue_id=? AND kind IN ('archive_verified','archive_rejected') AND details LIKE ?",(issue['id'],id+':%')).fetchone(),'Candidate already assessed')
        kind='archive_verified' if decision=='verify' else 'archive_rejected'
        c.execute('INSERT INTO issue_records VALUES (?,?,?,?,?,?)',(uid(),issue['id'],kind,id+': '+assessment,user,now()))
        log(c,user,'verify_archive_master' if decision=='verify' else 'reject_archive_master',id)
        return {'id':id}
