import base64, hashlib, os, re, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import app
from lab_security import LocalAuthLimit

class PrivacySecurityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        app.DB=Path(self.tmp.name)/'db'; app.init()
        self.client=TestClient(app.app); self.admin=('admin',app.ADMIN_PASSWORD)
    def tearDown(self): self.tmp.cleanup()
    def enroll(self, label='Private demo label'):
        token=self.client.post('/api/tokens',auth=self.admin).json()['url'].split('#')[1]
        return self.client.post('/api/mobile/enroll',json={'token':token,'label':label,'consent':True}).json()
    def test_invalid_input_is_not_echoed(self):
        secret='SENSITIVE-invalid-token'
        r=self.client.post('/api/mobile/enroll',json={'token':secret,'label':'Test','consent':True})
        self.assertEqual(r.status_code,422); self.assertNotIn(secret,r.text)
        self.assertEqual(r.json(),{'detail':'Invalid request fields'})
    def test_malformed_json_not_echoed(self):
        r=self.client.post('/api/enroll',content='{"token":"secret-unclosed',headers={'Content-Type':'application/json'})
        self.assertEqual(r.status_code,422); self.assertNotIn('secret-unclosed',r.text)
    def test_large_body_rejected(self):
        r=self.client.post('/api/enroll',json={'token':'x'*17000})
        self.assertEqual(r.status_code,413); self.assertEqual(r.headers['Cache-Control'],'no-store')
    def test_streamed_large_body_rejected(self):
        r=self.client.post('/api/enroll',content=iter([b'x'*9000,b'y'*9000]),headers={'Content-Type':'application/json'})
        self.assertEqual(r.status_code,413)
    def test_csp_matches_page_scripts_and_styles(self):
        for path,auth in [('/',self.admin),('/enroll',None)]:
            r=self.client.get(path,auth=auth); self.assertEqual(r.status_code,200)
            csp=r.headers['Content-Security-Policy']; self.assertNotIn('unsafe-inline',csp)
            for tag in ['script','style']:
                for block in re.findall(fr'<{tag}>(.*?)</{tag}>',r.text,re.S):
                    self.assertIn('sha256-'+base64.b64encode(hashlib.sha256(block.encode()).digest()).decode(),csp)
            self.assertIn("frame-ancestors 'none'",csp)
            self.assertIn('geolocation=()',r.headers['Permissions-Policy'])
    def test_docs_not_exposed(self):
        for path in ['/docs','/redoc','/openapi.json']:
            self.assertEqual(self.client.get(path).status_code,404)
    def test_rate_limit_and_recovery(self):
        now=[100.0]; limiter=LocalAuthLimit(limit=3,window=60,clock=lambda:now[0])
        with patch('app.ADMIN_LIMIT',limiter):
            for _ in range(3): self.assertEqual(self.client.get('/api/devices',auth=('admin','bad')).status_code,401)
            r=self.client.get('/api/devices',auth=self.admin); self.assertEqual(r.status_code,429); self.assertEqual(r.headers['Retry-After'],'60')
            now[0]+=60; self.assertEqual(self.client.get('/api/devices',auth=self.admin).status_code,200)
    def test_release_removes_label(self):
        d=self.enroll(); self.client.post(f"/api/devices/{d['id']}/simulate",auth=self.admin,json={'action':'release'})
        r=self.client.get('/api/devices',auth=self.admin); self.assertNotIn('Private demo label',r.text); self.assertEqual(r.json()[0]['state'],'RELEASED')
    def test_disconnect_is_terminal(self):
        d=self.enroll(); h={'Authorization':'Bearer '+d['session']}
        self.assertEqual(self.client.post('/api/mobile/disconnect',headers=h).status_code,200)
        row=self.client.get('/api/devices',auth=self.admin).json()[0]; self.assertEqual(row['state'],'RELEASED'); self.assertEqual(row['label'],'Released demo')
        self.assertEqual(self.client.post(f"/api/devices/{d['id']}/simulate",auth=self.admin,json={'action':'lock'}).status_code,409)
    def test_purge_is_authenticated_and_isolated(self):
        a=self.enroll(); b=self.enroll('Retain active fixture')
        self.client.post(f"/api/devices/{a['id']}/simulate",auth=self.admin,json={'action':'release'})
        path='/api/lab/privacy/purge-released'
        self.assertEqual(self.client.post(path).status_code,401)
        self.assertEqual(self.client.post(path,auth=self.admin,headers={'Origin':'https://example.org'}).status_code,403)
        self.assertEqual(self.client.post(path,auth=self.admin).json()['purged'],1)
        self.assertEqual(self.client.post(path,auth=self.admin).json()['purged'],0)
        self.assertEqual([r['id'] for r in self.client.get('/api/devices',auth=self.admin).json()],[b['id']])
        self.assertNotIn(a['id'],self.client.get('/api/events',auth=self.admin).text)
        self.assertEqual(self.client.get('/api/mobile/status',headers={'Authorization':'Bearer '+b['session']}).status_code,200)
    def test_startup_cleanup(self):
        d=self.enroll()
        with app.conn() as c:
            c.execute("UPDATE devices SET state='RELEASED' WHERE id=?",(d['id'],))
            c.execute("INSERT INTO tokens VALUES ('expired',0,0)")
        app.init(); app.init()
        with app.conn() as c:
            self.assertEqual(c.execute('SELECT label FROM devices').fetchone()[0],'Released demo')
            self.assertEqual(c.execute('SELECT count(*) FROM tokens').fetchone()[0],0)
            self.assertEqual(c.execute('SELECT count(*) FROM mobile_sessions').fetchone()[0],0)
    @unittest.skipUnless(os.name=='posix','POSIX permissions only')
    def test_db_permissions(self): self.assertEqual(app.DB.stat().st_mode & 0o777,0o600)
