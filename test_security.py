import tempfile, unittest, concurrent.futures
from pathlib import Path
from fastapi.testclient import TestClient
import app

class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        app.DB = Path(self.temp.name) / 'test.db'; app.init()
        self.client = TestClient(app.app); self.admin = ('admin', app.ADMIN_PASSWORD)
    def tearDown(self): self.temp.cleanup()
    def token(self): return self.client.post('/api/tokens', auth=self.admin).json()['url'].split('#')[1]
    def enroll(self, t, **kwargs):
        return self.client.post('/api/mobile/enroll', json=dict(token=t,label='Lab',consent=True,**kwargs) if not kwargs else {'token':t,'label':'Lab','consent':True,**kwargs})
    def test_concurrent_redemption(self):
        t = self.token()
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda _: self.enroll(t).status_code, range(6)))
        self.assertEqual(sorted(results), [200,400,400,400,400,400])
        self.assertEqual(len(self.client.get('/api/devices',auth=self.admin).json()), 1)
    def test_cancel_pending(self):
        t = self.token(); u = self.token(); self.assertEqual(self.enroll(t).status_code,200)
        self.assertEqual(self.client.post('/api/tokens/revoke').status_code,401)
        self.assertEqual(self.client.post('/api/tokens/revoke',auth=self.admin).json()['revoked'],1)
        self.assertEqual(self.enroll(u).status_code,400)
        self.assertEqual(self.enroll(self.token()).status_code,200)
    def test_cross_origin(self):
        self.assertEqual(self.client.post('/api/tokens',auth=self.admin,headers={'Origin':'https://evil.example'}).status_code,403)
        self.assertEqual(self.client.post('/api/tokens',auth=self.admin,headers={'Sec-Fetch-Site':'cross-site'}).status_code,403)
        self.assertEqual(self.client.post('/api/tokens',auth=self.admin,headers={'Origin':'http://testserver'}).status_code,200)
    def test_host(self):
        self.assertEqual(self.client.get('/enroll',headers={'Host':'evil.example'}).status_code,400)
    def test_headers(self):
        for r in [self.client.get('/enroll'), self.client.get('/api/devices'), self.client.post('/api/tokens',auth=self.admin)]:
            self.assertEqual(r.headers['Cache-Control'],'no-store'); self.assertEqual(r.headers['Referrer-Policy'],'no-referrer'); self.assertEqual(r.headers['X-Frame-Options'],'DENY')
    def test_input_validation(self):
        t=self.token()
        self.assertEqual(self.enroll(t,consent='true').status_code,422)
        self.assertEqual(self.enroll(t,label='   ').status_code,400)
        self.assertEqual(self.enroll('!'*43).status_code,422)
        self.assertEqual(self.enroll(t).status_code,200)
    def test_session_does_not_expose_other_device(self):
        a=self.enroll(self.token()).json(); b=self.enroll(self.token()).json()
        r=self.client.get('/api/mobile/status',headers={'Authorization':'Bearer '+a['session']})
        self.assertEqual(r.json()['id'],a['id']); self.assertNotEqual(r.json()['id'],b['id'])
        self.assertEqual(self.client.get('/api/devices',headers={'Authorization':'Bearer '+a['session']}).status_code,401)
if __name__=='__main__': unittest.main()
