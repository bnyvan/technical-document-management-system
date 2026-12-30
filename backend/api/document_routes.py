from fastapi import APIRouter, Depends, Header

from fastapi.responses import Response

from backend.schemas.inputs import DocumentInput, FileInput, ReplicaInput

from backend.services.authorization_service import actor as authenticate

from backend.services.document_service import files as service_files

from backend.services.document_service import issues as service_issues

from backend.services.document_service import create as service_create

from backend.services.document_service import documents as service_documents

router = APIRouter()



def actor(authorization: str = Header(default="")):
    return authenticate(authorization)

@router.get('/api/documents')
def documents(role=Depends(actor)):
    return service_documents(role)

@router.post('/api/documents', status_code=201)
def create(data: DocumentInput, role=Depends(actor)):
    return service_create(data, role)

@router.get('/api/documents/{id}/issues')
def issues(id: str, role=Depends(actor)):
    return service_issues(id, role)

@router.get('/api/issues/{id}/files')
def files(id: str, role=Depends(actor)):
    return service_files(id, role)
