from fastapi import APIRouter, Depends, Header

from fastapi.responses import Response

from backend.schemas.inputs import DocumentInput, FileInput, ReplicaInput

from backend.services.authorization_service import actor as authenticate

from backend.services.replica_service import replica as service_replica

from backend.services.vault_service import download as service_download

from backend.services.vault_service import upload as service_upload

router = APIRouter()



def actor(authorization: str = Header(default="")):
    return authenticate(authorization)

@router.post('/api/issues/{id}/working-file', status_code=201)
def upload(id: str, data: FileInput, role=Depends(actor)):
    return service_upload(id, data, role)

@router.get('/api/files/{id}/download')
def download(id: str, role=Depends(actor)):
    return Response(service_download(id, role), media_type='application/octet-stream', headers={'Content-Disposition': 'attachment; filename=document.txt'})

@router.post('/api/files/{id}/replica', status_code=201)
def replica(id: str, data: ReplicaInput, role=Depends(actor)):
    return service_replica(id, data, role)

@router.get('/api/files/{id}/assessment')
def assessment(id: str, role=Depends(actor)):
    from backend.database import transaction
    from backend.services.authorization_service import require
    with transaction() as c:
        require(c,role,'read')
        row=c.execute('SELECT * FROM replica_assessments WHERE file_id=?',(id,)).fetchone()
        return dict(row) if row else None
