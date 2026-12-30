import hashlib
import base64
import binascii
from backend.exceptions import guard, ForbiddenError
from .common import now, uid
from backend.repositories.base import get
from backend.database import transaction, lock_document
from backend import database
from .authorization_service import require, effective
from .audit_service import log
from backend.schemas.inputs import FileInput
from . import file_storage

def digest(data):
    return hashlib.sha256(data).hexdigest()


def add_file(c, issue, name, role, content, source=None):
    id = uid()
    path = file_storage.write(id, role, content)
    database.register_created_file(c, path)
    checksum = digest(content)
    file_storage.read(id, role, checksum)
    c.execute(
        "INSERT INTO files VALUES (?,?,?,?,?,?,?,?)",
        (id, issue, name, role, checksum, source,
         str(path.relative_to(database.DB.parent)), now()),
    )
    return id


def verified(file):
    return file_storage.read(file['id'], file['role'], file['checksum'])


def original(c, issue):
    f = c.execute("SELECT * FROM files WHERE issue_id=? AND role='original'", (issue,)).fetchone()
    guard(f is not None, 'Controlled original required')
    verified(f)
    return f


def upload(id: str, data: FileInput, role):
    with transaction() as c:
        require(c, role, 'edit')
        i = get(c, 'issues', id)
        lock_document(c, i['document_id'])
        i = get(c, 'issues', id)
        from .policy_service import protection
        protection(c,id,role)
        guard(i['status'] == 'in_preparation', 'Only drafts can be edited')
        guard(i['author'] == role, 'Only draft owner can edit')
        previous = c.execute("SELECT id FROM files WHERE issue_id=? AND role='working' ORDER BY created_at DESC, id DESC LIMIT 1", (id,)).fetchone()
        guard(data.encoding in ('text', 'base64'), 'Unsupported encoding')
        try:
            content = base64.b64decode(data.content, validate=True) if data.encoding == 'base64' else data.content.encode()
        except (ValueError, binascii.Error):
            guard(False, 'Invalid base64 file content')
        guard(0 < len(content) <= 10 * 1024 * 1024, 'File must be between 1 byte and 10 MiB')
        f = add_file(c, id, data.name, 'working', content, previous['id'] if previous else None)
        log(c, role, 'upload_working', f)
        return {'id': f}


def download(id: str, role):
    with transaction() as c:
        require(c, role, 'read')
        f = get(c, 'files', id)
        guard(not c.execute('SELECT 1 FROM retired_working_files WHERE file_id=?', (id,)).fetchone(), 'Working file retired')
        i = get(c, 'issues', f['issue_id'])
        check_download(c,f,i,role)
        data = verified(f)
        log(c, role, 'download', id)
        return data


def check_download(c,f,i,role):
    require(c,role,"read")
    from .policy_service import protection
    protection(c,i['id'],role)
    perms=effective(c,role)
    staff=any(p in perms for p in ('edit','approve','revise'))
    if f['role'] in ('archive_master','signature'):
        require(c,role,{'archive_master':'download_archive_master','signature':'download_signature'}[f['role']])
    if not staff and (i['status'] != 'released' or f['role'] not in ('original','viewing_copy','archive_master','signature')):
        raise ForbiddenError('File access restricted by lifecycle or role')
