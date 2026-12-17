"""Local-only demonstration: no Android permissions, no actual device restriction."""
import base64, hashlib, hmac, io, secrets, sqlite3, time, re, os
from pathlib import Path
from contextlib import contextmanager
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from lab_security import LocalAuthLimit, BodyLimit, page_csp
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.security import HTTPBasic, HTTPBasicCredentials, HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, StrictBool
import qrcode
from compatibility import DeviceProfile, assessment, FAMILIES
from provider_lab import FixtureRequest, readiness, preview
from provider_eligibility import report as eligibility_report
from sandbox_evaluation import SandboxRequest, readiness as sandbox_readiness, evaluate as sandbox_evaluate
from lifecycle_lab import LifecycleRequest, SCENARIOS, run as run_lifecycle
from recovery_lab import RecoveryRequest, SCENARIOS as RECOVERY_SCENARIOS, preview as recovery_preview
import support_lab
from identity import EnrollmentProof, ChallengeRequest, ChallengeProof, message, verify

DB = Path(__file__).with_name('demo.sqlite3')
ADMIN_PASSWORD = secrets.token_urlsafe(18)
app = FastAPI(title='EMI provisioning — simulation only', docs_url=None, redoc_url=None, openapi_url=None)
ADMIN_LIMIT = LocalAuthLimit()
CSP = page_csp([Path(__file__).with_name(name).read_text() for name in ('dashboard.html','enroll.html')])
app.add_middleware(BodyLimit)

@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Never echo submitted tokens, signatures, or unknown input fields.
    return JSONResponse({'detail':'Invalid request fields'},status_code=422)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1', 'localhost', 'testserver'])

@app.middleware('http')
async def protect_lab(request: Request, call_next):
    origin = request.headers.get('origin')
    if request.method == 'POST' and (request.headers.get('sec-fetch-site') == 'cross-site' or (origin is not None and origin != str(request.base_url).rstrip('/'))):
        response = JSONResponse({'detail':'Cross-origin request rejected'}, status_code=403)
    else:
        response = await call_next(request)
    response.headers['Cache-Control'] = 'no-store'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Content-Security-Policy'] = CSP
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    return response

security = HTTPBasic()
mobile_security = HTTPBearer(auto_error=False)

@contextmanager
def conn():
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    try:
        with c:
            yield c
    finally:
        c.close()

def init():
    # Private file permissions on POSIX; Windows relies on the local user ACL.
    if not DB.exists():
        try:
            fd = os.open(DB, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        except FileExistsError:
            pass
    if os.name == 'posix': DB.chmod(0o600)
    with conn() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS tokens (digest TEXT PRIMARY KEY, expires INTEGER NOT NULL, used INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS devices (id TEXT PRIMARY KEY, label TEXT NOT NULL, state TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, device TEXT NOT NULL, action TEXT NOT NULL, ts INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS mobile_sessions (digest TEXT PRIMARY KEY, device TEXT NOT NULL, expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS device_profiles (device TEXT PRIMARY KEY REFERENCES devices(id) ON DELETE CASCADE, manufacturer TEXT NOT NULL, brand TEXT NOT NULL, model TEXT NOT NULL, android_release TEXT NOT NULL, sdk INTEGER NOT NULL, device_lock_feature INTEGER NOT NULL CHECK(device_lock_feature IN (0,1)), reported_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS lab_identities (device TEXT PRIMARY KEY REFERENCES devices(id) ON DELETE CASCADE, public_key TEXT NOT NULL, expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS lab_challenges (device TEXT PRIMARY KEY REFERENCES lab_identities(device) ON DELETE CASCADE, purpose TEXT NOT NULL, nonce TEXT NOT NULL, expires INTEGER NOT NULL);''')
        support_lab.init_support(c)
        # Clean up credentials left behind by earlier demo releases.
        c.execute("DELETE FROM mobile_sessions WHERE device IN (SELECT id FROM devices WHERE state='RELEASED')")
        c.execute("DELETE FROM lab_identities WHERE device IN (SELECT id FROM devices WHERE state='RELEASED')")
        c.execute("DELETE FROM device_profiles WHERE device IN (SELECT id FROM devices WHERE state='RELEASED')")
        c.execute("UPDATE devices SET label='Released demo' WHERE state='RELEASED'")
        c.execute('DELETE FROM mobile_sessions WHERE expires<=?',(int(time.time()),))
        c.execute('DELETE FROM lab_challenges WHERE expires<=?',(int(time.time()),))
        c.execute('DELETE FROM tokens WHERE expires<=? OR used=1',(int(time.time()),))
        # Expired signed identities have no further lab authentication purpose.
        c.execute('DELETE FROM mobile_sessions WHERE device IN (SELECT device FROM lab_identities WHERE expires<=?)',(int(time.time()),))
        c.execute('DELETE FROM lab_identities WHERE expires<=?',(int(time.time()),))
init()

def auth(creds: HTTPBasicCredentials = Depends(security)):
    valid = hmac.compare_digest(creds.username.encode(), b'admin') & hmac.compare_digest(creds.password.encode(), ADMIN_PASSWORD.encode())
    if not ADMIN_LIMIT.allow(valid):
        raise HTTPException(429,'Local admin rate limit reached',headers={'Retry-After':'60'})
    if not valid:
        raise HTTPException(401, 'Invalid credentials', headers={'WWW-Authenticate':'Basic'})

def digest(token): return hashlib.sha256(token.encode()).hexdigest()

class Enroll(BaseModel):
    token: str = Field(pattern=r'^[A-Za-z0-9_-]{43}$')
    label: str = Field(min_length=1, max_length=80)
    consent: StrictBool

class MobileEnroll(Enroll):
    profile: DeviceProfile | None = None

class SignedEnroll(MobileEnroll):
    proof: EnrollmentProof

class Action(BaseModel):
    action: str

@app.post('/api/tokens', dependencies=[Depends(auth)])
def issue():
    token = secrets.token_urlsafe(32)
    with conn() as c: c.execute('INSERT INTO tokens(digest,expires) VALUES (?,?)',(digest(token), int(time.time())+600))
    url = 'http://127.0.0.1:8000/enroll#'+token
    buf=io.BytesIO(); qrcode.make(url).save(buf,format='PNG')
    return {'url':url, 'qr':'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode(), 'expires_in':600}

def register(data: Enroll, mobile=False, identity_key=None):
    if not data.consent: raise HTTPException(400,'Consent required')
    profile = getattr(data, "profile", None) if mobile else None
    if profile is not None and not profile.share_consent:
        raise HTTPException(400, "Optional compatibility sharing requires consent")
    label = data.label.strip()
    if not label: raise HTTPException(400,'Demo label required')
    with conn() as c:
        c.execute('BEGIN IMMEDIATE')
        result=c.execute('UPDATE tokens SET used=1 WHERE digest=? AND used=0 AND expires>?',(digest(data.token),int(time.time())))
        if result.rowcount != 1: raise HTTPException(400,'Invalid, expired or already used token')
        device=secrets.token_hex(12)
        c.execute('INSERT INTO devices VALUES (?,?,?)',(device,label,'ACTIVE'))
        c.execute('INSERT INTO events(device,action,ts) VALUES (?,?,?)',(device,'ENROLLED',int(time.time())))
        if profile is not None:
            c.execute('INSERT INTO device_profiles VALUES (?,?,?,?,?,?,?,?)', (device, profile.manufacturer, profile.brand, profile.model, profile.android_release, profile.sdk, int(profile.device_lock_feature), int(time.time())))
        if identity_key is not None:
            c.execute('INSERT INTO lab_identities VALUES (?,?,?)', (device, identity_key, int(time.time())+86400))
        if mobile:
            session = secrets.token_urlsafe(32)
            c.execute('INSERT INTO mobile_sessions VALUES (?,?,?)',(digest(session),device,int(time.time())+3600))
    result = {'id':device,'state':'ACTIVE','mode':'SIMULATION_ONLY'}
    if mobile: result.update(session=session, expires_in=3600, compatibility=assessment(profile.model_dump() if profile else None))
    if identity_key is not None: result.update(identity='LAB_P256', identity_expires_in=86400)
    return result

@app.post('/api/enroll')
def enroll(data: Enroll):
    return register(data)

@app.post('/api/mobile/enroll')
def mobile_enroll(data: MobileEnroll):
    return register(data, mobile=True)

@app.post('/api/lab/identity/enroll')
def signed_enroll(data: SignedEnroll):
    if not verify(data.proof.public_key, data.proof.signature, message('enroll', data.token)):
        raise HTTPException(401, 'Invalid enrollment proof')
    return register(data, mobile=True, identity_key=data.proof.public_key)

@app.post('/api/lab/identity/challenge')
def challenge(data: ChallengeRequest):
    now = int(time.time())
    with conn() as c:
        c.execute('BEGIN IMMEDIATE')
        row = c.execute('SELECT expires FROM lab_identities WHERE device=?',(data.device,)).fetchone()
        if not row or row['expires'] <= now:
            raise HTTPException(401,'Unknown or expired lab identity')
        nonce = secrets.token_urlsafe(32)
        c.execute('INSERT OR REPLACE INTO lab_challenges VALUES (?,?,?,?)',(data.device,data.purpose,nonce,now+60))
    return {'nonce':nonce,'expires_in':60,'mode':'SIMULATION_ONLY'}

@app.post('/api/lab/identity/prove')
def prove(data: ChallengeProof):
    now = int(time.time())
    with conn() as c:
        c.execute('BEGIN IMMEDIATE')
        row = c.execute('SELECT i.public_key,i.expires AS identity_expires,q.nonce,q.purpose,q.expires FROM lab_identities i JOIN lab_challenges q ON i.device=q.device WHERE i.device=?',(data.device,)).fetchone()
        if not row or row['expires'] <= now or row['identity_expires'] <= now or row['purpose'] != data.purpose or not hmac.compare_digest(row['nonce'],data.nonce) or not verify(row['public_key'],data.signature,message(data.purpose,data.device,data.nonce)):
            raise HTTPException(401,'Invalid or expired proof')
        c.execute('DELETE FROM lab_challenges WHERE device=?',(data.device,))
        c.execute('DELETE FROM mobile_sessions WHERE device=?',(data.device,))
        if data.purpose == 'disconnect':
            release_demo(c, data.device)
            return {'disconnected':True,'mode':'SIMULATION_ONLY'}
        session=secrets.token_urlsafe(32)
        ttl=min(3600,row['identity_expires']-now)
        c.execute('INSERT INTO mobile_sessions VALUES (?,?,?)',(digest(session),data.device,now+ttl))
        return {'id':data.device,'session':session,'expires_in':ttl,'mode':'SIMULATION_ONLY'}

def mobile_digest(creds: HTTPAuthorizationCredentials = Depends(mobile_security)):
    if not creds or not re.fullmatch(r'[A-Za-z0-9_-]{43}', creds.credentials):
        raise HTTPException(401,'Invalid or expired session')
    return digest(creds.credentials)

@app.get('/api/mobile/status')
def mobile_status(key: str = Depends(mobile_digest)):
    with conn() as c:
        row = c.execute('SELECT d.id,d.state FROM mobile_sessions s JOIN devices d ON d.id=s.device WHERE s.digest=? AND s.expires>? AND d.state!="RELEASED"',(key,int(time.time()))).fetchone()
        if not row: raise HTTPException(401,'Invalid or expired session')
        return dict(dict(row), mode='SIMULATION_ONLY', compatibility=assessment(read_profile(c, row['id'])))

@app.post('/api/tokens/revoke', dependencies=[Depends(auth)])
def revoke_pending():
    with conn() as c:
        count = c.execute('UPDATE tokens SET used=1 WHERE used=0 AND expires>?', (int(time.time()),)).rowcount
    return {'revoked':count}

@app.post('/api/mobile/disconnect')
def mobile_disconnect(key: str = Depends(mobile_digest)):
    with conn() as c:
        c.execute('BEGIN IMMEDIATE')
        row = c.execute('SELECT device FROM mobile_sessions WHERE digest=? AND expires>?',(key,int(time.time()))).fetchone()
        if row:
            if c.execute('SELECT 1 FROM lab_identities WHERE device=?',(row['device'],)).fetchone():
                raise HTTPException(403,'Signed disconnect proof required')
            release_demo(c, row['device'])
        c.execute('DELETE FROM mobile_sessions WHERE digest=?',(key,))
    return {'disconnected':True}


def release_demo(c, device):
    c.execute("UPDATE devices SET state='RELEASED', label='Released demo' WHERE id=?",(device,))
    c.execute('DELETE FROM device_profiles WHERE device=?',(device,))
    c.execute('DELETE FROM lab_identities WHERE device=?',(device,))
    c.execute('DELETE FROM mobile_sessions WHERE device=?',(device,))


@app.post('/api/lab/privacy/purge-released', dependencies=[Depends(auth)])
def purge_released():
    """Remove released synthetic records and linked local events, no device contact."""
    with conn() as c:
        c.execute('BEGIN IMMEDIATE')
        c.execute("DELETE FROM mobile_sessions WHERE device IN (SELECT id FROM devices WHERE state='RELEASED')")
        c.execute("DELETE FROM events WHERE device IN (SELECT id FROM devices WHERE state='RELEASED')")
        count = c.execute("DELETE FROM devices WHERE state='RELEASED'").rowcount
    return {'purged':count,'mode':'SIMULATION_ONLY'}


def read_profile(c, device):
    row = c.execute('SELECT manufacturer,brand,model,android_release,sdk,device_lock_feature,reported_at FROM device_profiles WHERE device=?',(device,)).fetchone()
    return dict(dict(row), device_lock_feature=bool(row['device_lock_feature'])) if row else None

@app.get('/api/lab/provider-eligibility', dependencies=[Depends(auth)])
def provider_eligibility_report():
    return eligibility_report()

@app.get('/api/lab/sandbox', dependencies=[Depends(auth)])
def sandbox_report():
    return sandbox_readiness()

@app.post('/api/lab/sandbox/preview', dependencies=[Depends(auth)])
def sandbox_preview(data: SandboxRequest):
    return sandbox_evaluate(data.scenario)

@app.get('/api/lab/providers', dependencies=[Depends(auth)])
def provider_readiness():
    return readiness()

@app.post('/api/lab/providers/preview', dependencies=[Depends(auth)])
def provider_fixture(data: FixtureRequest):
    return preview(data.scenario)

@app.get('/api/lab/lifecycle', dependencies=[Depends(auth)])
def lifecycle_scenarios():
    return {'scenarios':SCENARIOS, 'mode':'SYNTHETIC_LIFECYCLE_ONLY', 'real_control':False}

@app.post('/api/lab/lifecycle/preview', dependencies=[Depends(auth)])
def lifecycle_preview(data: LifecycleRequest):
    return run_lifecycle(data.scenario)

@app.get('/api/lab/recovery', dependencies=[Depends(auth)])
def recovery_scenarios():
    return {'scenarios':RECOVERY_SCENARIOS, 'mode':'SYNTHETIC_RECOVERY_ONLY', 'real_control':False}

@app.post('/api/lab/recovery/preview', dependencies=[Depends(auth)])
def recovery_fixture(data: RecoveryRequest):
    return recovery_preview(data.scenario)

def support_device(c, key):
    row=c.execute("SELECT d.id FROM mobile_sessions s JOIN devices d ON d.id=s.device WHERE s.digest=? AND s.expires>? AND d.state!='RELEASED'",(key,int(time.time()))).fetchone()
    if not row: raise HTTPException(401,'Invalid or expired session')
    return row['id']

@app.get('/api/mobile/support')
def customer_support_list(key: str = Depends(mobile_digest)):
    with conn() as c:
        c.execute('BEGIN')
        return support_lab.list_tickets(c,support_device(c,key))

@app.post('/api/mobile/support')
def customer_support_create(data: support_lab.TicketRequest, key: str = Depends(mobile_digest)):
    with conn() as c:
        c.execute('BEGIN IMMEDIATE')
        return support_lab.create(c,support_device(c,key),data.category)

@app.get('/api/lab/support', dependencies=[Depends(auth)])
def admin_support_list():
    with conn() as c:
        c.execute('BEGIN')
        return support_lab.list_tickets(c)

@app.post('/api/lab/support', dependencies=[Depends(auth)])
def admin_support_create(data: support_lab.AdminTicketRequest):
    with conn() as c:
        c.execute('BEGIN IMMEDIATE')
        return support_lab.create(c,data.device,data.category)

@app.post('/api/lab/support/{ticket}/update', dependencies=[Depends(auth)])
def admin_support_update(ticket: str, data: support_lab.TicketUpdate):
    with conn() as c:
        c.execute('BEGIN IMMEDIATE')
        return support_lab.update(c,ticket,data.action)

@app.get('/api/compatibility/catalogue', dependencies=[Depends(auth)])
def compatibility_catalogue():
    return {'families': sorted(set(FAMILIES.values())), 'eligibility':'UNVERIFIED', 'mode':'SIMULATION_ONLY'}

@app.get('/api/devices', dependencies=[Depends(auth)])
def devices():
    with conn() as c:
        result = []
        for r in c.execute('SELECT * FROM devices ORDER BY rowid DESC'):
            profile = read_profile(c, r['id'])
            result.append(dict(dict(r), profile=profile, compatibility=assessment(profile)))
        return result

@app.get('/api/events', dependencies=[Depends(auth)])
def events():
    with conn() as c: return [dict(r) for r in c.execute('SELECT * FROM events ORDER BY id DESC LIMIT 100')]

@app.post('/api/devices/{device}/simulate', dependencies=[Depends(auth)])
def simulate(device: str, data: Action):
    allowed={'ACTIVE':{'lock':'SIMULATED_LOCKED','release':'RELEASED'},'SIMULATED_LOCKED':{'unlock':'ACTIVE','release':'RELEASED'},'RELEASED':{}}
    with conn() as c:
        c.execute('BEGIN IMMEDIATE')
        row=c.execute('SELECT state FROM devices WHERE id=?',(device,)).fetchone()
        if not row: raise HTTPException(404,'Device not found')
        new=allowed[row['state']].get(data.action)
        if not new: raise HTTPException(409,'Invalid transition')
        c.execute('UPDATE devices SET state=? WHERE id=?',(new,device))
        if new == 'RELEASED':
            release_demo(c, device)
        c.execute('INSERT INTO events(device,action,ts) VALUES (?,?,?)',(device,data.action.upper(),int(time.time())))
    return {'state':new,'mode':'SIMULATION_ONLY'}

@app.get('/',response_class=HTMLResponse,dependencies=[Depends(auth)])
def home(): return Path(__file__).with_name('dashboard.html').read_text()

@app.get('/enroll',response_class=HTMLResponse)
def page(): return Path(__file__).with_name('enroll.html').read_text()

if __name__=='__main__':
    import uvicorn
    print('Local demo only. Admin username: admin; password:',ADMIN_PASSWORD,flush=True)
    uvicorn.run(app,host='127.0.0.1',port=8000,access_log=False)
