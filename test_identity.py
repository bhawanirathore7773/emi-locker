import base64, tempfile, time, unittest, concurrent.futures
from pathlib import Path
from fastapi.testclient import TestClient
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
import app
from identity import message

class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); app.DB=Path(self.tmp.name)/'db'; app.init()
        self.client=TestClient(app.app); self.admin=('admin',app.ADMIN_PASSWORD)
        self.key=ec.generate_private_key(ec.SECP256R1())
    def tearDown(self): self.tmp.cleanup()
    def enc(self,b): return base64.b64encode(b).decode()
    def sign(self,p,s,n='',key=None): return self.enc((key or self.key).sign(message(p,s,n),ec.ECDSA(hashes.SHA256())))
    def token(self): return self.client.post('/api/tokens',auth=self.admin).json()['url'].split('#')[1]
    def enrollment(self,t=None):
        t=t or self.token()
        return dict(token=t,label='Lab only',consent=True,proof=dict(public_key=self.enc(self.key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)),signature=self.sign('enroll',t)))
    def enroll(self,p=None): return self.client.post('/api/lab/identity/enroll',json=p or self.enrollment())
    def start(self): return self.enroll().json()
    def challenge(self,d,p='renew'): return self.client.post('/api/lab/identity/challenge',json=dict(device=d,purpose=p))
    def payload(self,d,p='renew',key=None):
        n=self.challenge(d,p).json()['nonce']; return dict(device=d,purpose=p,nonce=n,signature=self.sign(p,d,n,key))
    def prove(self,p): return self.client.post('/api/lab/identity/prove',json=p)
    def status(self,s): return self.client.get('/api/mobile/status',headers={'Authorization':'Bearer '+s})
    def test_registration_and_replay(self):
        p=self.enrollment(); self.assertEqual(self.enroll(p).status_code,200); self.assertEqual(self.enroll(p).status_code,400)
    def test_invalid_key_proof_does_not_consume_qr(self):
        p=self.enrollment(); bad=dict(p,proof=dict(p['proof'],signature=self.sign('enroll',p['token'],key=ec.generate_private_key(ec.SECP256R1()))))
        self.assertEqual(self.enroll(bad).status_code,401); self.assertEqual(self.enroll(p).status_code,200)
    def test_malformed_key(self):
        p=self.enrollment(); p['proof']['public_key']='!!!!'; self.assertEqual(self.enroll(p).status_code,401)
    def test_renew_rotates_session_and_replay_fails(self):
        a=self.start(); p=self.payload(a['id']); r=self.prove(p); self.assertEqual(r.status_code,200)
        self.assertEqual(self.status(a['session']).status_code,401); self.assertEqual(self.status(r.json()['session']).json()['id'],a['id']); self.assertEqual(self.prove(p).status_code,401)
    def test_wrong_key_and_purpose(self):
        a=self.start(); p=self.payload(a['id'],key=ec.generate_private_key(ec.SECP256R1())); self.assertEqual(self.prove(p).status_code,401)
        p=self.payload(a['id']); self.assertEqual(self.prove(dict(p,purpose='disconnect')).status_code,401); self.assertEqual(self.prove(p).status_code,200)
    def test_expired_challenge(self):
        a=self.start(); p=self.payload(a['id']);
        with app.conn() as c: c.execute('UPDATE lab_challenges SET expires=?',(int(time.time())-1,))
        self.assertEqual(self.prove(p).status_code,401)
    def test_renew_expired_session(self):
        a=self.start()
        with app.conn() as c: c.execute('UPDATE mobile_sessions SET expires=0')
        self.assertEqual(self.status(a['session']).status_code,401); self.assertEqual(self.prove(self.payload(a['id'])).status_code,200)
    def test_identity_expiry(self):
        a=self.start(); p=self.payload(a['id'])
        with app.conn() as c: c.execute('UPDATE lab_identities SET expires=0')
        self.assertEqual(self.prove(p).status_code,401); self.assertEqual(self.challenge(a['id']).status_code,401)
    def test_disconnect_revokes_identity_and_session(self):
        a=self.start(); self.assertEqual(self.prove(self.payload(a['id'],'disconnect')).status_code,200); self.assertEqual(self.status(a['session']).status_code,401); self.assertEqual(self.challenge(a['id']).status_code,401)
    def test_admin_release_revokes(self):
        a=self.start(); p=self.payload(a['id']); self.assertEqual(self.client.post(f"/api/devices/{a['id']}/simulate",auth=self.admin,json={'action':'release'}).status_code,200); self.assertEqual(self.prove(p).status_code,401); self.assertEqual(self.status(a['session']).status_code,401)
    def test_concurrent_replay(self):
        a=self.start(); p=self.payload(a['id'])
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: codes=list(pool.map(lambda _: self.prove(p).status_code,range(4)))
        self.assertEqual(sorted(codes),[200,401,401,401])
    def test_other_device_nonce_rejected(self):
        a=self.start(); b=self.start(); p=self.payload(a['id']); self.challenge(b['id']); self.assertEqual(self.prove(dict(p,device=b['id'])).status_code,401)
    def test_legacy_disconnect_requires_signed_proof(self):
        a=self.start(); self.assertEqual(self.client.post('/api/mobile/disconnect',headers={'Authorization':'Bearer '+a['session']}).status_code,403); self.assertEqual(self.status(a['session']).status_code,200); self.assertEqual(self.prove(self.payload(a['id'],'disconnect')).status_code,200)
