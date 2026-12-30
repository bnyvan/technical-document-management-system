"""Password authentication and revocable opaque sessions (not JWT)."""
import hashlib, secrets, os, time
from backend.exceptions import UnauthorizedError, ForbiddenError
from backend.database import transaction

def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + ':' + hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()

def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()

def seed(c):
    for name in ('engineer','reviewer','viewer','admin'):
        if not c.execute('SELECT 1 FROM users WHERE username=?',(name,)).fetchone():
            password = os.environ.get('TDMS_'+name.upper()+'_PASSWORD', '123456')
            c.execute('INSERT INTO users VALUES (?,?,?)',(name,password_hash(password),1))
            c.execute('INSERT INTO user_roles VALUES (?,?)',(name,name))
    for p in ('read','manage_users','manage_roles'):
        c.execute('INSERT INTO permissions VALUES (?,?) ON CONFLICT DO NOTHING',('admin',p))

def login(username,password):
    with transaction() as c:
        row=c.execute('SELECT * FROM users WHERE username=?',(username,)).fetchone()
        if not row or not row['active'] or not secrets.compare_digest(row['password_hash'],password_hash(password,row['password_hash'].split(':')[0])):
            raise UnauthorizedError('Invalid credentials')
        token=secrets.token_urlsafe(32)
        c.execute('INSERT INTO sessions VALUES (?,?,?)',(token_hash(token),username,int(time.time())+28800))
        return {'token':token,'username':username,'permissions':effective(c,username)}

def actor(authorization):
    if not authorization.startswith('Bearer '): raise UnauthorizedError('Login required')
    with transaction() as c:
        row=c.execute('SELECT s.username FROM sessions s JOIN users u ON u.username=s.username WHERE s.token_hash=? AND s.expires>? AND u.active=1',(token_hash(authorization[7:]),int(time.time()))).fetchone()
        if not row: raise UnauthorizedError('Invalid or expired session')
        return row['username']

def effective(c,user):
    return [r[0] for r in c.execute('SELECT DISTINCT p.permission FROM permissions p JOIN user_roles r ON r.role=p.role WHERE r.username=?',(user,))]

def require(c,role,permission):
    if permission not in effective(c,role): raise ForbiddenError('Permission denied')
