"""Conservative demo retention policy: retire only verified duplicate working bytes."""
from .audit_service import log
from .common import now
from .file_storage import path_for, read


def retire_redundant_working(c, issue_id, approved, actor):
    original_bytes = read(approved['id'], 'original', approved['checksum'])
    for row in c.execute("SELECT * FROM files WHERE issue_id=? AND role='working' AND id NOT IN (SELECT file_id FROM retired_working_files)", (issue_id,)):
        if row['checksum'] != approved['checksum']:
            continue
        if read(row['id'], 'working', row['checksum']) != original_bytes:
            continue
        c.execute('INSERT INTO retired_working_files VALUES (?,?)', (row['id'], now()))
        c.retire_paths.append(path_for(row['id'], 'working'))
        log(c, actor, 'retire_duplicate_working', row['id'])


def archive_replaced(c, issue_id, actor):
    c.execute("UPDATE issues SET phase='archiving',status='replaced',flag='not_latest_revision' WHERE id=?", (issue_id,))
    log(c, actor, 'archive_replaced', issue_id)
