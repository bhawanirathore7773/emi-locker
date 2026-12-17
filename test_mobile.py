import tempfile, unittest, time
from pathlib import Path
from fastapi.testclient import TestClient
import app

class MobileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        app.DB = Path(self.temp.name) / 'test.db'; app.init()
        self.client = TestClient(app.app); self.admin = ('admin', app.ADMIN_PASSWORD)
    def tearDown(self): self.temp.cleanup()
    def token(self): return self.client.post('/api/tokens', auth=self.admin).json()['url'].split('#')[1]
    def enroll(self, token=None, consent=True):
        return self.client.post('/api/mobile/enroll', json={'token':token or self.token(),'label':'Lab device','consent':consent})
    def headers(self, result): return {'Authorization':'Bearer '+result['session']}
    def test_consent_and_replay(self):
        token=self.token(); self.assertEqual(self.enroll(token,False).status_code,400)
        self.assertEqual(self.enroll(token).status_code,200)
        self.assertEqual(self.enroll(token).status_code,400)
    def test_expired_token(self):
        token=self.token()
        with app.conn() as c: c.execute('UPDATE tokens SET expires=?',(int(time.time())-1,))
        self.assertEqual(self.enroll(token).status_code,400)
    def test_status_isolation_and_lifecycle(self):
        a=self.enroll().json(); b=self.enroll().json(); h=self.headers(a)
        self.assertEqual(self.client.get('/api/mobile/status',headers=h).json()['id'],a['id'])
        for action,state in [('lock','SIMULATED_LOCKED'),('unlock','ACTIVE'),('release','RELEASED')]:
            self.assertEqual(self.client.post(f"/api/devices/{a['id']}/simulate",auth=self.admin,json={'action':action}).status_code,200)
            response=self.client.get('/api/mobile/status',headers=h)
            if state=='RELEASED': self.assertEqual(response.status_code,401)
            else: self.assertEqual(response.json()['state'],state)
            self.assertEqual(self.client.get('/api/mobile/status',headers=self.headers(b)).json()['state'],'ACTIVE')
        self.assertEqual(self.client.post(f"/api/devices/{b['id']}/simulate",headers=h,json={'action':'lock'}).status_code,401)
    def test_status_auth(self):
        self.assertEqual(self.client.get('/api/mobile/status').status_code,401)
        self.assertEqual(self.client.get('/api/mobile/status',headers={'Authorization':'Bearer '+'a'*43}).status_code,401)
    def test_disconnect(self):
        a=self.enroll().json(); h=self.headers(a)
        self.assertEqual(self.client.post('/api/mobile/disconnect',headers=h).status_code,200)
        self.assertEqual(self.client.get('/api/mobile/status',headers=h).status_code,401)
    def test_session_expiry_and_hash(self):
        a=self.enroll().json()
        with app.conn() as c:
            row=c.execute('SELECT digest FROM mobile_sessions').fetchone()
            self.assertEqual(row['digest'],app.digest(a['session'])); self.assertNotEqual(row['digest'],a['session'])
            c.execute('UPDATE mobile_sessions SET expires=?',(int(time.time())-1,))
        self.assertEqual(self.client.get('/api/mobile/status',headers=self.headers(a)).status_code,401)
if __name__=='__main__': unittest.main()
