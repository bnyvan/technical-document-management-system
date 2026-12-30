"""Append-only human-entered notices and signature evidence references."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from backend.api.auth_routes import identity
from backend.database import transaction, lock_document
from backend.repositories.base import get
from backend.services.authorization_service import require
from backend.services.common import uid, now
from backend.services.audit_service import log
from backend.exceptions import guard
router=APIRouter(prefix='/api')
class Record(BaseModel):
    kind: str
    details: str = Field(min_length=1,max_length=4000)
@router.get('/issues/{id}/records')
def records(id:str,user=Depends(identity)):
    with transaction() as c:
        require(c,user,'read');get(c,'issues',id)
        return [dict(r) for r in c.execute('SELECT * FROM issue_records WHERE issue_id=? ORDER BY created_at',(id,))]
@router.post('/issues/{id}/records',status_code=201)
def add_record(id:str,data:Record,user=Depends(identity)):
    with transaction() as c:
        i=get(c,'issues',id);lock_document(c,i['document_id']);i=get(c,'issues',id)
        from backend.services.policy_service import protection
        protection(c,id,user)
        guard(data.kind in ('revision_notice','protection_notice','archive_master_plan','migration_plan'),'Unknown record kind')
        require(c,user,{'revision_notice':'edit','archive_master_plan':'create_archive_master','migration_plan':'prepare_migration','protection_notice':'approve'}[data.kind])
        if data.kind=='revision_notice':
            guard(i['author']==user and i['previous_id'] and i['status']=='in_preparation','Revision owner and draft required')
        guard(data.details.strip(),'Details required')
        n=uid();c.execute('INSERT INTO issue_records VALUES (?,?,?,?,?,?)',(n,id,data.kind,data.details,user,now()));log(c,user,data.kind,n)
        return {'id':n}
