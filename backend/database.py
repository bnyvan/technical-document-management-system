"""SQLAlchemy Core transactions; PostgreSQL in deployment, SQLite for local tests."""
import os
from pathlib import Path
from contextlib import contextmanager
from functools import lru_cache
from sqlalchemy import (create_engine, MetaData, Table, Column, Text, Integer,
                        ForeignKey, UniqueConstraint, Index, text, event, inspect)
from sqlalchemy.exc import IntegrityError
from backend.exceptions import ConflictError

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.environ.get('TDMS_DB', ROOT / 'data' / 'tdms.sqlite3'))
metadata = MetaData()
def s(name, **kw): return Column(name, Text, **kw)
documents = Table('documents', metadata, s('id', primary_key=True), s('number', unique=True, nullable=False), s('title', nullable=False), s('author', nullable=False), s('current_issue'), s('created_at', nullable=False))
issues = Table('issues', metadata, s('id', primary_key=True), Column('document_id', Text, ForeignKey('documents.id'), nullable=False), Column('revision', Integer, nullable=False), Column('previous_id', Text, ForeignKey('issues.id')), s('author', nullable=False), s('phase', nullable=False), s('status', nullable=False), s('flag'), s('created_at', nullable=False), UniqueConstraint('document_id','revision'))
files = Table('files', metadata, s('id', primary_key=True), Column('issue_id', Text, ForeignKey('issues.id'), nullable=False), s('name', nullable=False), s('role', nullable=False), s('checksum', nullable=False), Column('source_id', Text, ForeignKey('files.id')), s('storage_path', nullable=False), s('created_at', nullable=False))
audit = Table('audit', metadata, Column('id', Integer, primary_key=True, autoincrement=True), s('actor'), s('action'), s('target'), s('created_at'))
permissions = Table('permissions', metadata, s('role', primary_key=True), s('permission', primary_key=True))
users = Table('users', metadata, s('username', primary_key=True), s('password_hash', nullable=False), Column('active', Integer, nullable=False))
user_roles = Table('user_roles', metadata, Column('username', Text, ForeignKey('users.username'), primary_key=True), s('role', primary_key=True))
sessions = Table('sessions', metadata, s('token_hash', primary_key=True), Column('username', Text, ForeignKey('users.username'), nullable=False), Column('expires', Integer, nullable=False))
retired = Table('retired_working_files', metadata, Column('file_id', Text, ForeignKey('files.id'), primary_key=True), s('retired_at', nullable=False))
replica_assessments = Table('replica_assessments', metadata, Column('file_id', Text, ForeignKey('files.id'), primary_key=True), s('fidelity', nullable=False), s('purpose', nullable=False), s('assessment', nullable=False), s('assessor', nullable=False), s('created_at', nullable=False))
issue_records = Table('issue_records', metadata, s('id', primary_key=True), Column('issue_id', Text, ForeignKey('issues.id'), nullable=False), s('kind', nullable=False), s('details', nullable=False), s('actor', nullable=False), s('created_at', nullable=False))
for name, table, col, predicate in [('one_open',issues,issues.c.document_id,"status IN ('in_preparation','in_review','approved')"),('one_original',files,files.c.issue_id,"role='original'")]:
    Index(name,col,unique=True,sqlite_where=text(predicate),postgresql_where=text(predicate))

@lru_cache(maxsize=32)
def engine_for(url):
    engine = create_engine(url, pool_pre_ping=True)
    if engine.dialect.name == 'sqlite':
        @event.listens_for(engine, 'connect')
        def configure(conn, record):
            conn.execute('PRAGMA foreign_keys=ON')
            conn.execute('PRAGMA busy_timeout=15000')
    return engine

def engine():
    DB.parent.mkdir(parents=True, exist_ok=True)
    return engine_for(os.environ.get('TDMS_DATABASE_URL') or f'sqlite:///{DB}')

class Row:
    def __init__(self, row): self.row = row
    def keys(self): return self.row._mapping.keys()
    def __getitem__(self, key): return self.row[key] if isinstance(key,int) else self.row._mapping[key]
class Result:
    def __init__(self, result): self.result = result
    def fetchone(self):
        row = self.result.fetchone()
        return Row(row) if row is not None else None
    def __iter__(self): return (Row(row) for row in self.result)
class StorageConnection:
    def __init__(self, connection):
        self.connection = connection
        self.created_files = []
        self.retire_paths = []
    def execute(self, sql, params=()):
        parts = sql.split('?')
        if len(parts) != len(params)+1: raise ValueError('Parameter mismatch')
        statement = ''.join(part + (f':p{i}' if i<len(params) else '') for i,part in enumerate(parts))
        return Result(self.connection.execute(text(statement), {f'p{i}':v for i,v in enumerate(params)}))

def register_created_file(connection,path): connection.created_files.append(path)

def lock_document(c, document_id):
    stmt = documents.select().where(documents.c.id == document_id)
    c.connection.execute(stmt.with_for_update()).first()

@contextmanager
def transaction():
    with engine().connect() as conn:
        c = StorageConnection(conn)
        try:
            if conn.dialect.name == 'sqlite': conn.exec_driver_sql('BEGIN IMMEDIATE')
            else: conn.begin()
            yield c
            conn.commit()
        except Exception as exc:
            conn.rollback()
            for path in reversed(c.created_files): path.unlink(missing_ok=True)
            if isinstance(exc, IntegrityError): raise ConflictError('Database constraint conflict') from exc
            raise
        else:
            # Database retirement is authoritative; failed physical cleanup is retried at startup.
            for path in c.retire_paths:
                try: path.unlink(missing_ok=True)
                except OSError: pass

def initialize():
    metadata.create_all(engine())
    with transaction() as c:
        first_run = not c.execute('SELECT 1 FROM users LIMIT 1').fetchone()
        for role, perms in {'engineer':['read','create','edit','submit','revise','cancel','replica','create_archive_master','prepare_migration'],'reviewer':['read','approve','reject','release','create_archive_master','verify_archive_master','upload_signature','prepare_migration','authorize_migration','restricted_access'],'viewer':['read']}.items():
            for p in perms if first_run else []:
                c.execute('INSERT INTO permissions VALUES (?,?) ON CONFLICT DO NOTHING',(role,p))
        from backend.services.authorization_service import seed
        if first_run: seed(c)
        # Upgrade only unchanged legacy demo credentials; preserve custom passwords.
        from backend.services.authorization_service import password_hash
        import os
        for name in ('engineer','reviewer','viewer','admin'):
            row=c.execute('SELECT password_hash FROM users WHERE username=?',(name,)).fetchone()
            if row and row['password_hash']==password_hash(name+'-demo-2026',row['password_hash'].split(':')[0]):
                c.execute('UPDATE users SET password_hash=? WHERE username=?',(password_hash(os.environ.get('TDMS_'+name.upper()+'_PASSWORD','123456')),name))
                c.execute('DELETE FROM sessions WHERE username=?',(name,))
        # One-time permission upgrade, tracked in existing role permissions.
        if not c.execute("SELECT 1 FROM audit WHERE action='rc5_signature_permission_upgrade'").fetchone():
            for role,permission in [('engineer','upload_signature'),('reviewer','verify_signature')]:
                c.execute('INSERT INTO permissions VALUES (?,?) ON CONFLICT DO NOTHING',(role,permission))
            from backend.services.audit_service import log
            log(c,'system','rc5_signature_permission_upgrade','roles')
        # Grant new permissions once to existing roles with preservation duties.
        if not c.execute("SELECT 1 FROM audit WHERE action='preservation_download_permission_upgrade'").fetchone():
            for role,permission in [('engineer','download_archive_master'),('reviewer','download_archive_master'),('engineer','download_signature'),('reviewer','download_signature')]:
                c.execute('INSERT INTO permissions VALUES (?,?) ON CONFLICT DO NOTHING',(role,permission))
            from backend.services.audit_service import log
            log(c,'system','preservation_download_permission_upgrade','roles')
        for row in c.execute('SELECT f.id FROM files f JOIN retired_working_files r ON r.file_id=f.id'):
            from backend.services.file_storage import path_for
            c.retire_paths.append(path_for(row['id'],'working'))
