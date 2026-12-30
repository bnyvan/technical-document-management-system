from fastapi import APIRouter, Depends, Header

from fastapi.responses import Response

from backend.schemas.inputs import DocumentInput, FileInput, ReplicaInput

from backend.services.authorization_service import actor as authenticate

from backend.services.revision_service import revise as service_revise

from backend.services.workflow_service import transition as service_transition

router = APIRouter()



def actor(authorization: str = Header(default="")):
    return authenticate(authorization)

@router.post('/api/issues/{id}/transition/{action}')
def transition(id: str, action: str, role=Depends(actor)):
    return service_transition(id, action, role)

@router.post('/api/issues/{id}/revise', status_code=201)
def revise(id: str, role=Depends(actor)):
    return service_revise(id, role)
