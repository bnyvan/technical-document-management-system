from fastapi.testclient import TestClient
from backend import main, database
import pytest

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, 'DB', tmp_path / 'test.db')
    import os
    url = os.environ.get("TDMS_TEST_DATABASE_URL")
    monkeypatch.delenv("TDMS_DATABASE_URL", raising=False)
    if url:
        from sqlalchemy.engine import make_url
        assert make_url(url).database == "tdms_test", "Use a disposable tdms_test database only"
        monkeypatch.setenv("TDMS_DATABASE_URL", url)
        database.metadata.drop_all(database.engine())
    try:
        with TestClient(main.app) as c:
            yield c
    finally:
        if url:
            database.metadata.drop_all(database.engine())

def call(c, path, role='engineer', data=None, method='POST'):
    token = c.post('/api/login',json={'username':role,'password':'123456'}).json()['token']
    return c.request(method, '/api/' + path, headers={'Authorization': 'Bearer ' + token}, json=data)

def released(c):
    d = call(c, 'documents', data={'number': 'DWG-001', 'title': 'Drawing'}).json()
    i = d['issue_id']
    assert call(c, f'issues/{i}/working-file', data={'name': 'a.txt', 'content': 'original'}).status_code == 201
    for a, r in [('submit', 'engineer'), ('approve', 'reviewer'), ('release', 'reviewer')]:
        assert call(c, f'issues/{i}/transition/{a}', r).status_code == 200
    return (d, i)

def test_revision(client):
    d, i = released(client)
    n = call(client, f'issues/{i}/revise').json()['issue_id']
    assert call(client, f'issues/{i}/revise').status_code == 409
    rows = call(client, f"documents/{d['id']}/issues", method='GET').json()
    assert rows[0]['flag'] == 'under_revision' and rows[0]['status'] == 'released'
    assert call(client, f'issues/{n}/transition/submit').status_code == 409
    assert call(client, f'issues/{n}/records',data={'kind':'revision_notice','details':'Change dimensions; effective on release'}).status_code == 201
    for a, r in [('submit', 'engineer'), ('approve', 'reviewer'), ('release', 'reviewer')]:
        assert call(client, f'issues/{n}/transition/{a}', r).status_code == 200
    rows = call(client, f"documents/{d['id']}/issues", method='GET').json()
    assert rows[0]['status'] == 'replaced' and rows[1]['status'] == 'released'
    assert call(client, f'issues/{i}/revise').status_code == 409

def test_guards(client):
    d = call(client, 'documents', data={'number': 'D', 'title': 'Test'}).json()
    i = d['issue_id']
    assert call(client, 'documents', data={'number': 'D', 'title': 'Test'}).status_code == 409
    assert call(client, f'issues/{i}/transition/submit').status_code == 409
    assert call(client, f'issues/{i}/transition/approve').status_code == 403
    assert call(client, f'issues/{i}/transition/release', 'reviewer').status_code == 409
    assert client.get('/api/documents').status_code == 401

def test_integrity(client):
    d, i = released(client)
    with database.transaction() as c:
        f = c.execute("SELECT * FROM files WHERE issue_id=? AND role='original'", (i,)).fetchone()
        path = database.DB.parent / f['storage_path']
        path.chmod(0o600)
        path.write_bytes(b'tampered')
    assert call(client, f'issues/{i}/revise').status_code == 409

def test_cancel(client):
    d, i = released(client)
    n = call(client, f'issues/{i}/revise').json()['issue_id']
    assert call(client, f'issues/{n}/transition/cancel').status_code == 200
    assert call(client, f'issues/{i}/revise').status_code == 201


def test_binary_upload_and_download(client):
    import base64

    data = b'%PDF-1.7\n\x00\xffsample'
    document = call(client, 'documents', data={'number': 'PDF-001', 'title': 'Binary drawing'}).json()
    issue = document['issue_id']
    response = call(client, f'issues/{issue}/working-file', data={
        'name': 'drawing.pdf',
        'content': base64.b64encode(data).decode(),
        'encoding': 'base64',
    })
    assert response.status_code == 201
    for action, role in [('submit', 'engineer'), ('approve', 'reviewer'), ('release', 'reviewer')]:
        assert call(client, f'issues/{issue}/transition/{action}', role).status_code == 200
    files = call(client, f'issues/{issue}/files', method='GET').json()
    original = next(file for file in files if file['role'] == 'original')
    assert call(client, f"files/{original['id']}/download", method='GET').content == data
    assert client.get('/').status_code == 200
    assert client.get('/static/app.js').status_code == 200


def test_physical_storage_and_clone(client):
    d, i = released(client)
    files = call(client, f'issues/{i}/files', method='GET').json()
    original = next(f for f in files if f['role'] == 'original')
    path = database.DB.parent / original['storage_path']
    assert path.parent.name == 'vault'
    assert path.read_bytes() == b'original'
    assert not path.stat().st_mode & 0o222
    n = call(client, f'issues/{i}/revise').json()['issue_id']
    clone = call(client, f'issues/{n}/files', method='GET').json()[0]
    assert clone['source_id'] == original['id']
    assert clone['checksum'] == original['checksum']
    assert (database.DB.parent / clone['storage_path']).read_bytes() == b'original'
    assert clone['storage_path'].startswith('workspace/')
    with database.transaction() as c:
        from sqlalchemy import inspect
        assert 'content' not in {r['name'] for r in inspect(c.connection).get_columns('files')}


def test_storage_rollback(client):
    from backend.services.vault_service import add_file
    with pytest.raises(Exception):
        with database.transaction() as c:
            add_file(c, 'missing-issue', 'test.txt', 'working', b'test')
    assert not list((database.DB.parent / 'workspace').glob('*'))


def test_retention_preserves_lineage_and_original(client):
    d, i = released(client)
    rows = call(client, f'issues/{i}/files', method='GET').json()
    assert [r['role'] for r in rows] == ['original']
    with database.transaction() as c:
        old = c.execute("SELECT * FROM files WHERE issue_id=? AND role='working'", (i,)).fetchone()
        assert rows[0]['source_id'] == old['id']
        assert not (database.DB.parent / old['storage_path']).exists()
    assert call(client, f"files/{old['id']}/download", method='GET').status_code == 409
    assert call(client, f"files/{rows[0]['id']}/download", method='GET').content == b'original'


def test_concurrent_revision(client):
    from concurrent.futures import ThreadPoolExecutor
    d, i = released(client)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: call(client, f'issues/{i}/revise').status_code, range(2)))
    assert sorted(results) == [201, 409]

def test_auth_and_configurable_roles(client):
    assert client.get('/api/documents',headers={'Authorization':'Bearer demo-engineer'}).status_code==401
    assert client.post('/api/login',json={'username':'engineer','password':'wrong'}).status_code==401
    assert call(client,'admin/roles',method='GET').status_code==403
    assert call(client,'admin/roles','admin',{'role':'designer','permission':'read'}).status_code==200
    assert call(client,'admin/roles','admin',{'role':'designer','permission':'create'}).status_code==200
    assert call(client,'admin/users','admin',{'username':'alice','password':'test-password-123','role':'designer'}).status_code==201
    token=client.post('/api/login',json={'username':'alice','password':'test-password-123'}).json()['token']
    h={'Authorization':'Bearer '+token}
    assert client.post('/api/documents',headers=h,json={'number':'NEW','title':'New drawing'}).status_code==201
    assert client.get('/api/documents',headers=h).json()[0]['author']=='alice'
    assert client.post('/api/logout',headers=h).status_code==200
    assert client.get('/api/documents',headers=h).status_code==401

def test_permission_revoke_persists_and_admin_guard(client):
    assert call(client,'admin/roles/viewer','admin',{'permissions':[]},'PUT').status_code==200
    database.initialize()
    assert call(client,'documents','viewer',method='GET').status_code==403
    assert call(client,'admin/roles/admin','admin',{'permissions':['read']},'PUT').status_code==409
    assert call(client,'admin/users/admin','admin',{'role':'admin','active':False},'PUT').status_code==409
    assert call(client,'admin/users/viewer','admin',{'role':'viewer','active':False},'PUT').status_code==200
    assert client.post('/api/login',json={'username':'viewer','password':'123456'}).status_code==401

def test_records_and_assessment(client):
    import base64
    d,i=released(client)
    f=next(f for f in call(client,f'issues/{i}/files',method='GET').json() if f['role']=='original')
    assert call(client,f'files/{f["id"]}/replica',data={'fidelity':'equivalent'}).status_code==403
    assert call(client,'admin/roles/reviewer','admin',{'permissions':['read','approve','replica']},'PUT').status_code==200
    r=call(client,f'files/{f["id"]}/replica','reviewer',{'fidelity':'equivalent','name':'copy.txt','purpose':'inspection','assessment':'Human checked required dimensions','content':base64.b64encode(b'copy').decode()})
    assert r.status_code==201
    assert call(client,f'files/{r.json()["id"]}/assessment',method='GET').json()['fidelity']=='equivalent'
    assert call(client,f'issues/{i}/records','reviewer',{'kind':'protection_notice','details':'Internal use'}).status_code==201
    assert any(r['kind']=='protection_notice' for r in call(client,f'issues/{i}/records',method='GET').json())


def test_explicit_role_and_user_access(client):
    data={'role':'inspector','permissions':['read']}
    assert call(client,'admin/role-definitions','engineer',data).status_code==403
    assert call(client,'admin/role-definitions','admin',data).status_code==201
    assert call(client,'admin/role-definitions','admin',data).status_code==409
    assert call(client,'admin/users','admin',{'username':'inspector1','password':'test-password-123','role':'inspector'}).status_code==201
    assert call(client,'admin/users/inspector1/access','admin',method='GET').json()['permissions']==['read']
    assert call(client,'admin/users/inspector1/access','viewer',method='GET').status_code==403
    assert call(client,'admin/roles/inspector','admin',method='DELETE').status_code==409
    assert call(client,'admin/users/inspector1','admin',{'role':'viewer','active':True},'PUT').status_code==200
    assert call(client,'admin/roles/inspector','admin',method='DELETE').status_code==200
    assert 'inspector' not in call(client,'admin/catalog','admin',method='GET').json()['roles']


def test_preservation_transfer(client):
    import base64
    _, issue = released(client)
    payload = {'kind':'migration_candidate','name':'new.txt','content':base64.b64encode(b'new format').decode(),'assessment':'Human assessed format transfer'}
    assert call(client,f'issues/{issue}/preservation','viewer',payload).status_code == 403
    for kind in ('archive_master','migration_candidate'):
        payload['kind']=kind
        payload['signature_metadata']={'party':'customer','medium':'electronic','organization':'Demo','signatory':'Demo','date':'2026-01-01'}
        response=call(client,f'issues/{issue}/preservation','reviewer',payload)
        assert response.status_code == 201
    candidate=response.json()['id']
    assert call(client,f'files/{candidate}/transfer-original','reviewer').status_code == 200
    rows=call(client,f'issues/{issue}/files',method='GET').json()
    assert sum(f['role']=='original' for f in rows)==1
    old=next(f for f in rows if f['role']=='former_original')
    assert call(client,f'files/{old["id"]}/download',method='GET').content==b'original'
    assert call(client,f'files/{candidate}/transfer-original','reviewer').status_code==409
    assert call(client,f'issues/{issue}/revise').status_code==201


def test_internal_archive(client):
    _, issue=released(client)
    payload={'kind':'archive_master','name':'copy','method':'internal_copy','assessment':'Pending human assessment','retention':'Company policy','fidelity':'clone'}
    r=call(client,f'issues/{issue}/preservation',data=payload)
    assert r.status_code==201
    f=r.json()['id']
    assert call(client,f'files/{f}/download',method='GET').content==b'original'
    assert call(client,f'files/{f}/verify-archive',data={'assessment':'checked'}).status_code==403
    assert call(client,f'files/{f}/verify-archive','reviewer',{'assessment':'Human assessed suitability'}).status_code==200

def test_release_policy(client):
    import base64
    d=call(client,'documents',data={'number':'POL-1','title':'Policy'}).json();i=d['issue_id']
    assert call(client,f'issues/{i}/working-file',data={'name':'a.txt','content':'original'}).status_code==201
    assert call(client,f'issues/{i}/policy','reviewer',{'signature_required':True,'restricted':True}).status_code==200
    assert call(client,f'issues/{i}/transition/submit').status_code==200
    assert call(client,f'issues/{i}/transition/approve','reviewer').status_code==200
    assert call(client,f'issues/{i}/transition/release','reviewer').status_code==409
    f=call(client,f'issues/{i}/preservation','reviewer',{'kind':'signature','name':'signed.txt','content':base64.b64encode(b'signed demo').decode(),'assessment':'demo','signature_metadata':{'party':'customer','medium':'electronic','organization':'Demo','signatory':'Demo','date':'2026-01-01'}}).json()['id']
    assert call(client,f'issues/{i}/transition/release','reviewer').status_code==409
    assert call(client,f'files/{f}/verify-signature','reviewer',{'assessment':'human checked','checks':[True]*5}).status_code==200
    assert call(client,f'issues/{i}/transition/release','reviewer').status_code==200
    assert call(client,f'files/{f}/download','viewer',method='GET').status_code==403
    assert any(r['kind']=='archive_request' for r in call(client,f'issues/{i}/records',method='GET').json())

def test_retention_due(client):
    d,i=released(client)
    r=call(client,f'issues/{i}/preservation',data={'kind':'archive_master','name':'copy','method':'internal_copy','assessment':'demo','retention':'2020-01-01','fidelity':'clone'})
    assert r.status_code==201
    assert call(client,f'issues/{i}/retention',method='GET').json()[0]['state']=='due_for_review'

def test_signature_separation(client):
    import base64
    i=call(client,'documents',data={'number':'SIG-2','title':'Signature'}).json()['issue_id']
    call(client,f'issues/{i}/working-file',data={'name':'a.txt','content':'original'})
    call(client,f'issues/{i}/transition/submit')
    call(client,f'issues/{i}/transition/approve','reviewer')
    payload={'kind':'signature','name':'signed.pdf','content':base64.b64encode(b'demo').decode(),'assessment':'demo','signature_metadata':{'party':'customer','medium':'electronic','organization':'Demo','signatory':'Demo','date':'2026-01-01'}}
    meta=payload['signature_metadata']
    meta['organization']=''
    assert call(client,f'issues/{i}/preservation',data=payload).status_code==409
    meta['organization']='Demo';meta['medium']='paper'
    assert call(client,f'issues/{i}/preservation',data=payload).status_code==409
    meta['medium']='electronic'
    r=call(client,f'issues/{i}/preservation',data=payload);assert r.status_code==201
    assert call(client,f'issues/{i}/preservation',data=payload).status_code==409
    assert call(client,f'issues/{i}/records',data={'kind':'signature_reference','details':'legacy'}).status_code==409
    f=r.json()['id'];assert call(client,f'files/{f}/verify-signature',data={'assessment':'checked','checks':[True]*5}).status_code==403
    assert call(client,f'files/{f}/verify-signature','reviewer',{'assessment':'checked','checks':[True]*4}).status_code==409
    assert call(client,f'files/{f}/verify-signature','reviewer',{'assessment':'checked','checks':[True]*5}).status_code==200

def test_archive_duplicate_and_alternative(client):
    import base64
    _, i=released(client)
    p={'kind':'archive_master','name':'copy','method':'internal_copy','assessment':'Preservation','fidelity':'clone'}
    assert call(client,f'issues/{i}/preservation',data=p).status_code==201
    assert call(client,f'issues/{i}/preservation',data=p).status_code==409
    p.update(method='manual',name='alternate.xml',content=base64.b64encode(b'<doc>original</doc>').decode(),fidelity='equivalent',alternative=True)
    assert call(client,f'issues/{i}/preservation',data=p).status_code==403
    assert call(client,f'issues/{i}/preservation','reviewer',p).status_code==201

def test_formal_notice(client):
    import json
    _, i=released(client)
    n=call(client,f'issues/{i}/revise').json()['issue_id']
    assert call(client,f'issues/{n}/policy','reviewer',{'revision_policy':'formal'}).status_code==200
    assert call(client,f'issues/{n}/transition/submit').status_code==409
    assert call(client,f'issues/{n}/records',data={'kind':'revision_notice','details':'short'}).status_code==201
    assert call(client,f'issues/{n}/transition/submit').status_code==409
    assert call(client,f'issues/{n}/records',data={'kind':'revision_notice','details':json.dumps(dict(change='size',location='drawing',impact='none',effective='release'))}).status_code==201
    assert call(client,f'issues/{n}/transition/submit').status_code==200

def test_archive_rejection_and_retry(client):
    _, i=released(client)
    p={'kind':'archive_master','name':'copy','method':'internal_copy','assessment':'Preservation','fidelity':'clone'}
    f=call(client,f'issues/{i}/preservation',data=p).json()['id']
    assert call(client,f'files/{f}/verify-archive','viewer',{'decision':'reject','assessment':'bad'}).status_code==403
    assert call(client,f'files/{f}/verify-archive','reviewer',{'decision':'reject','assessment':'Unsuitable format'}).status_code==200
    assert call(client,f'files/{f}/verify-archive','reviewer',{'assessment':'checked'}).status_code==409
    assert call(client,f'files/{f}/download','reviewer',method='GET').content==b'original'
    assert call(client,f'issues/{i}/preservation',data=p).status_code==201
    records=call(client,f'issues/{i}/records',method='GET').json()
    assert any(r['kind']=='archive_rejected' and r['details'].startswith(f) for r in records)

def test_restricted_download_all_roles(client):
    i=call(client,'documents',data={'number':'SEC-1','title':'Restricted'}).json()['issue_id']
    assert call(client,f'issues/{i}/working-file',data={'name':'a.txt','content':'original'}).status_code==201
    assert call(client,f'issues/{i}/transition/submit').status_code==200
    assert call(client,f'issues/{i}/policy','reviewer',{'restricted':True}).status_code==200
    assert call(client,f'issues/{i}/transition/approve','reviewer').status_code==200
    assert call(client,f'issues/{i}/transition/release','reviewer').status_code==200
    f=call(client,f'issues/{i}/preservation','reviewer',{'kind':'archive_master','name':'copy','method':'internal_copy','assessment':'demo','fidelity':'clone'}).json()['id']
    files=call(client,f'issues/{i}/files','reviewer',method='GET').json()
    for file in files:
        if file['role'] in ('original','archive_master'):
            assert call(client,f"files/{file['id']}/download",'viewer',method='GET').status_code==403
            assert call(client,f"files/{file['id']}/download",'reviewer',method='GET').status_code==200


def test_display_permissions_and_audit_targets(client):
    d,i=released(client)
    rows=call(client,f'issues/{i}/files','viewer',method='GET').json()
    original=next(f for f in rows if f['role']=='original')
    assert original['can_download'] is True
    logs=call(client,'audit','reviewer',method='GET').json()
    assert any(r['action']=='release' and r['target_label']=='Drawing.A' and r['target']==i for r in logs)
    n=call(client,f'issues/{i}/revise').json()['issue_id']
    assert call(client,f'issues/{n}/files','viewer',method='GET').json()==[]
    assert call(client,f'issues/{n}/files','engineer',method='GET').json()[0]['working_kind']=='source_clone'
    assert call(client,f'issues/{n}/records',data={'kind':'revision_notice','details':'Change'}).status_code==201
    assert call(client,f'issues/{n}/transition/submit').status_code==200
    assert call(client,f'issues/{n}/transition/approve','reviewer').status_code==200
    assert call(client,f'issues/{n}/files','viewer',method='GET').json()==[]


def test_final_integrity_and_migration_state(client):
    import base64
    _, i = released(client)
    rows=lambda:call(client,f'issues/{i}/files','reviewer',method='GET').json()
    old=next(f for f in rows() if f['role']=='original')
    assert old['integrity_status']=='verified'
    candidate=call(client,f'issues/{i}/preservation','reviewer',{'kind':'migration_candidate','name':'new.txt','content':base64.b64encode(b'new').decode(),'assessment':'Assessed'}).json()['id']
    assert next(f for f in rows() if f['id']==candidate)['can_transfer']
    assert call(client,f'files/{candidate}/transfer-original','reviewer').status_code==200
    f=next(f for f in rows() if f['id']==candidate)
    assert f['migration_state']=='transferred' and not f['can_transfer']
    assert call(client,f'files/{candidate}/transfer-original','reviewer').status_code==409
    new=next(f for f in rows() if f['role']=='original')
    path=database.DB.parent/new['storage_path'];path.chmod(0o600);path.write_bytes(b'bad')
    assert next(f for f in rows() if f['id']==new['id'])['integrity_status']=='failed'


def test_final_revision_protection_inherited(client):
    i=call(client,'documents',data={'number':'SEC-B','title':'Restricted'}).json()['issue_id']
    assert call(client,f'issues/{i}/working-file',data={'name':'a.txt','content':'original'}).status_code==201
    assert call(client,f'issues/{i}/transition/submit').status_code==200
    assert call(client,f'issues/{i}/policy','reviewer',{'restricted':True}).status_code==200
    for a in ('approve','release'): assert call(client,f'issues/{i}/transition/{a}','reviewer').status_code==200
    # Grant engineer restricted access using the existing configurable RBAC.
    with database.transaction() as c:
        c.execute("INSERT INTO permissions VALUES (?,?)",('engineer','restricted_access'))
    n=call(client,f'issues/{i}/revise').json()['issue_id']
    assert call(client,f'issues/{n}/records',data={'kind':'revision_notice','details':'Change'}).status_code==201
    assert call(client,f'issues/{n}/transition/submit').status_code==200
    for a in ('approve','release'): assert call(client,f'issues/{n}/transition/{a}','reviewer').status_code==200
    rows=call(client,f'issues/{n}/files','viewer',method='GET').json()
    f=next(f for f in rows if f['role']=='original')
    assert not f['can_download'] and f['integrity_status']=='unavailable'
    assert call(client,f"files/{f['id']}/download",'viewer',method='GET').status_code==403


def test_record_target_and_preservation_permission(client):
    _,i=released(client)
    f=call(client,f'issues/{i}/preservation',data={'kind':'archive_master','name':'copy','method':'internal_copy','assessment':'demo','fidelity':'clone'}).json()['id']
    assert call(client,f'files/{f}/download','viewer',method='GET').status_code==403
    rows=call(client,f'issues/{i}/files','viewer',method='GET').json()
    assert not next(x for x in rows if x['id']==f)['can_download']
    with database.transaction() as c:
        c.execute('INSERT INTO permissions VALUES (?,?)',('viewer','download_archive_master'))
    assert call(client,f'files/{f}/download','viewer',method='GET').status_code==200
    n=call(client,f'issues/{i}/revise').json()['issue_id']
    r=call(client,f'issues/{n}/records',data={'kind':'revision_notice','details':'Change'}).json()['id']
    logs=call(client,'audit','reviewer',method='GET').json()
    assert any(x['target']==r and x['target_label']=='Drawing.B' and 'Revision Notice' in x['target_detail'] for x in logs)
