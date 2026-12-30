from fastapi import APIRouter, Header, Depends
from pydantic import BaseModel, Field
from backend.database import transaction
from backend.services.authorization_service import actor, login, token_hash, effective, require, password_hash
from backend.services.audit_service import log
from backend.exceptions import guard
router=APIRouter(prefix='/api')
class Credentials(BaseModel):
    username: str = Field(min_length=1,max_length=64,pattern=r'^[a-zA-Z0-9_-]+$')
    password: str = Field(min_length=1,max_length=128)
class NewUser(Credentials):
    role: str
PERMISSIONS = {"read","create","edit","submit","revise","cancel","replica","approve","reject","release","manage_users","manage_roles","create_archive_master","verify_archive_master","upload_signature","verify_signature","prepare_migration","authorize_migration","restricted_access","download_archive_master","download_signature"}

class RoleUpdate(BaseModel):
    permissions: list[str]

class UserUpdate(BaseModel):
    role: str
    active: bool
    password: str | None = Field(default=None,min_length=12,max_length=128)

class Grant(BaseModel):
    role: str = Field(min_length=1,max_length=64,pattern=r'^[a-zA-Z0-9_-]+$')
    permission: str

def identity(authorization: str=Header(default='')): return actor(authorization)
@router.post('/login')
def sign_in(data: Credentials): return login(data.username,data.password)
@router.get('/me')
def me(user=Depends(identity)):
    with transaction() as c: return {'username':user,'permissions':effective(c,user)}
@router.post('/logout')
def logout(authorization: str=Header(default=''), user=Depends(identity)):
    with transaction() as c: c.execute('DELETE FROM sessions WHERE token_hash=?',(token_hash(authorization[7:]),))
    return {'ok':True}
@router.get('/admin/users')
def users(user=Depends(identity)):
    with transaction() as c:
        require(c,user,'manage_users')
        return [dict(r) for r in c.execute('SELECT u.username,u.active,r.role FROM users u LEFT JOIN user_roles r ON r.username=u.username ORDER BY u.username')]
@router.post('/admin/users',status_code=201)
def create_user(data:NewUser,user=Depends(identity)):
    with transaction() as c:
        require(c,user,'manage_users'); guard(len(data.password)>=12,'Password must have at least 12 characters')
        guard(c.execute('SELECT role FROM permissions WHERE role=? UNION SELECT role FROM user_roles WHERE role=?',(data.role,data.role)).fetchone(),'Unknown role')
        c.execute('INSERT INTO users VALUES (?,?,?)',(data.username,password_hash(data.password),1))
        c.execute('INSERT INTO user_roles VALUES (?,?)',(data.username,data.role)); log(c,user,'create_user',data.username)
    return {'username':data.username}
@router.get('/admin/roles')
def roles(user=Depends(identity)):
    with transaction() as c:
        require(c,user,'manage_roles'); return [dict(r) for r in c.execute('SELECT * FROM permissions ORDER BY role,permission')]
@router.post('/admin/roles')
def grant(data:Grant,user=Depends(identity)):
    with transaction() as c:
        require(c,user,'manage_roles'); guard(data.permission in {'read','create','edit','submit','revise','cancel','replica','approve','reject','release','manage_users','manage_roles'},'Unknown permission')
        c.execute('INSERT INTO permissions VALUES (?,?) ON CONFLICT DO NOTHING',(data.role,data.permission)); log(c,user,'grant_permission',data.role+':'+data.permission)
    return {'ok':True}


def lock_admin(c):
    if c.connection.dialect.name == 'postgresql':
        c.execute('LOCK TABLE users, user_roles, permissions IN SHARE ROW EXCLUSIVE MODE')

def protect_admin(c):
    guard(c.execute("SELECT 1 FROM users u JOIN user_roles r ON r.username=u.username JOIN permissions p ON p.role=r.role WHERE u.active=1 AND p.permission IN ('manage_users','manage_roles') GROUP BY u.username HAVING COUNT(DISTINCT p.permission)=2").fetchone(), 'At least one active administrator must retain both management permissions')

@router.get('/admin/catalog')
def catalog(user=Depends(identity)):
    with transaction() as c:
        if 'manage_roles' not in effective(c,user): require(c,user,'manage_users')
        return {'permissions':sorted(PERMISSIONS),'roles':[r[0] for r in c.execute('SELECT role FROM permissions UNION SELECT role FROM user_roles ORDER BY role')]}

@router.put('/admin/roles/{role}')
def replace_permissions(role:str,data:RoleUpdate,user=Depends(identity)):
    import re
    with transaction() as c:
        lock_admin(c); require(c,user,'manage_roles')
        guard(re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',role), 'Invalid role name')
        guard(set(data.permissions)<=PERMISSIONS,'Unknown permission')
        guard(data.permissions or c.execute('SELECT 1 FROM user_roles WHERE role=?',(role,)).fetchone(),'Unassigned role requires at least one permission')
        c.execute('DELETE FROM permissions WHERE role=?',(role,))
        for permission in sorted(set(data.permissions)):
            c.execute('INSERT INTO permissions VALUES (?,?)',(role,permission))
        protect_admin(c); log(c,user,'replace_permissions',role)
    return {'ok':True}

@router.put('/admin/users/{username}')
def update_user(username:str,data:UserUpdate,user=Depends(identity)):
    with transaction() as c:
        lock_admin(c); require(c,user,'manage_users')
        guard(c.execute('SELECT 1 FROM users WHERE username=?',(username,)).fetchone(),'Unknown user')
        guard(c.execute('SELECT role FROM permissions WHERE role=? UNION SELECT role FROM user_roles WHERE role=?',(data.role,data.role)).fetchone(),'Unknown role')
        c.execute('UPDATE users SET active=? WHERE username=?',(int(data.active),username))
        c.execute('DELETE FROM user_roles WHERE username=?',(username,))
        c.execute('INSERT INTO user_roles VALUES (?,?)',(username,data.role))
        if data.password: c.execute('UPDATE users SET password_hash=? WHERE username=?',(password_hash(data.password),username))
        if data.password or not data.active: c.execute('DELETE FROM sessions WHERE username=?',(username,))
        protect_admin(c); log(c,user,'update_user',username)
    return {'ok':True}


class NewRole(RoleUpdate):
    role: str = Field(min_length=1,max_length=64,pattern=r'^[a-zA-Z0-9_-]+$')

@router.post('/admin/role-definitions',status_code=201)
def create_role(data:NewRole,user=Depends(identity)):
    with transaction() as c:
        lock_admin(c); require(c,user,'manage_roles')
        guard(data.permissions and set(data.permissions)<=PERMISSIONS,'Select valid initial permissions')
        guard(not c.execute('SELECT role FROM permissions WHERE role=? UNION SELECT role FROM user_roles WHERE role=?',(data.role,data.role)).fetchone(),'Role already exists')
        for p in sorted(set(data.permissions)):
            c.execute('INSERT INTO permissions VALUES (?,?)',(data.role,p))
        log(c,user,'create_role',data.role)
    return {'ok':True}

@router.delete('/admin/roles/{role}')
def delete_role(role:str,user=Depends(identity)):
    with transaction() as c:
        lock_admin(c); require(c,user,'manage_roles')
        guard(not c.execute('SELECT 1 FROM user_roles WHERE role=?',(role,)).fetchone(),'Role is assigned to users')
        guard(c.execute('SELECT 1 FROM permissions WHERE role=?',(role,)).fetchone(),'Unknown role')
        c.execute('DELETE FROM permissions WHERE role=?',(role,)); protect_admin(c); log(c,user,'delete_role',role)
    return {'ok':True}

@router.get('/admin/users/{username}/access')
def user_access(username:str,user=Depends(identity)):
    with transaction() as c:
        require(c,user,'manage_users')
        row=c.execute('SELECT u.active,r.role FROM users u JOIN user_roles r ON r.username=u.username WHERE u.username=?',(username,)).fetchone()
        guard(row,'Unknown user')
        return {'username':username,'role':row['role'],'active':bool(row['active']),'permissions':effective(c,username) if row['active'] else []}
