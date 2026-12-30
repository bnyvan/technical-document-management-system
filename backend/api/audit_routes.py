from fastapi import APIRouter, Depends, Header

from fastapi.responses import Response

from backend.schemas.inputs import DocumentInput, FileInput, ReplicaInput

from backend.services.authorization_service import actor as authenticate

from backend.services.audit_service import audit as service_audit

router = APIRouter()



def actor(authorization: str = Header(default="")):
    return authenticate(authorization)

@router.get('/api/audit')
def audit(role=Depends(actor)):
    return service_audit(role)
