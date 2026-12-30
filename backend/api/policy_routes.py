from fastapi import APIRouter, Depends
from pydantic import BaseModel
from backend.api.auth_routes import identity
from backend.database import transaction, lock_document
from backend.repositories.base import get
from backend.services.authorization_service import require
from backend.services.policy_service import record, latest, retention_state
from backend.services.audit_service import log
from backend.services.vault_service import verified
from backend.exceptions import guard
router=APIRouter(prefix='/api')
class Policy(BaseModel):
    signature_required: bool=False
    restricted: bool=False
    revision_policy: str | None = None
@router.post('/issues/{id}/policy')
def policy(id:str,data:Policy,user=Depends(identity)):
    with transaction() as c:
        require(c,user,'approve'); i=get(c,'issues',id);lock_document(c,i['document_id']);i=get(c,'issues',id)
        guard(i['status'] in ('in_preparation','in_review','approved'),'Policy changes require an unreleased issue')
        record(c,id,'signature_policy','required' if data.signature_required else 'optional',user)
        record(c,id,'protection_policy','restricted' if data.restricted else 'open',user)
        if data.revision_policy is not None:
            guard(data.revision_policy in ('simplified','formal'),'Invalid revision policy')
            record(c,id,'revision_policy',data.revision_policy,user)
        log(c,user,'set_issue_policy',id)
        return {'ok':True}
@router.post('/files/{id}/verify-signature')
def signature(id:str,data:dict,user=Depends(identity)):
    with transaction() as c:
        require(c,user,'verify_signature');f=get(c,'files',id);i=get(c,'issues',f['issue_id']);lock_document(c,i['document_id'])
        from backend.services.policy_service import protection
        protection(c,i['id'],user)
        guard(f['role']=='signature','Signature evidence required');verified(f)
        note=str(data.get('assessment','')).strip();guard(0<len(note)<=4000,'Human assessment required')
        decision=data.get('decision','verify')
        guard(decision in ('verify','reject'),'Invalid decision')
        guard(i['status']=='approved','Signature decision requires approved issue')
        if decision=='verify':
            guard(data.get('checks')==[True]*5,'Complete all verification checks')
        kind='signature_verified' if decision=='verify' else 'signature_rejected'
        record(c,i['id'],kind,id+': '+note,user);log(c,user,kind,id)
        return {'ok':True}
@router.get('/issues/{id}/retention')
def retention(id:str,user=Depends(identity)):
    with transaction() as c:
        require(c,user,'read');get(c,'issues',id)
        return [{'file_id':r['details'].split(': ',1)[0],'retain_until':r['details'].split(': ',1)[1],'state':retention_state(r['details'].split(': ',1)[1])} for r in c.execute("SELECT * FROM issue_records WHERE issue_id=? AND kind='retention_date'",(id,))]
