import tempfile, unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
import app

class SupportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.prev=app.DB
        app.DB=Path(self.tmp.name)/'db'; app.init()
        self.client=TestClient(app.app); self.admin=('admin',app.ADMIN_PASSWORD)
    def tearDown(self):
        self.client.close(); app.DB=self.prev; self.tmp.cleanup()
    def device(self):
        token=self.client.post('/api/tokens',auth=self.admin).json()['url'].split('#')[1]
        r=self.client.post('/api/mobile/enroll',json={'token':token,'label':'Dummy','consent':True}); self.assertEqual(r.status_code,200)
        return r.json()
    def headers(self,d): return {'Authorization':'Bearer '+d['session']}
    def create(self,d,category='restoration',**extra): return self.client.post('/api/mobile/support',headers=self.headers(d),json={'category':category,**extra})
    def update(self,t,action): return self.client.post('/api/lab/support/'+t['id']+'/update',auth=self.admin,json={'action':action})
    def test_unauthenticated(self):
        for p in ('/api/mobile/support','/api/lab/support'):
            self.assertEqual(self.client.get(p).status_code,401)
            self.assertEqual(self.client.post(p,json={'category':'restoration','device':'x'}).status_code,401)
    def test_create_and_history(self):
        d=self.device(); t=self.create(d).json(); self.assertEqual(t['status'],'OPEN'); self.assertEqual(t['history'][0]['status'],'OPEN'); self.assertFalse(t['actual_restoration_verified']); self.assertFalse(t['actual_release_verified'])
    def test_isolation(self):
        a,b=self.device(),self.device(); t=self.create(a).json(); self.assertEqual(self.client.get('/api/mobile/support',headers=self.headers(b)).json(),[]); self.assertEqual(self.client.get('/api/mobile/support',headers=self.headers(a)).json()[0]['id'],t['id']); self.assertEqual(self.create(b,device=a['id']).status_code,422)
    def test_admin_create_and_list(self):
        d=self.device(); r=self.client.post('/api/lab/support',auth=self.admin,json={'device':d['id'],'category':'payment_dispute'}); self.assertEqual(r.status_code,200); self.assertEqual(self.client.get('/api/lab/support',auth=self.admin).json()[0]['id'],r.json()['id'])
    def test_duplicate_and_categories(self):
        d=self.device(); a=self.create(d).json(); self.assertEqual(a['id'],self.create(d).json()['id']); self.assertNotEqual(a['id'],self.create(d,'payment_dispute').json()['id'])
    def test_concurrent_duplicate(self):
        d=self.device()
        with ThreadPoolExecutor(max_workers=4) as pool: results=list(pool.map(lambda _:self.create(d).json()['id'],range(4)))
        self.assertEqual(len(set(results)),1)
    def test_transition_and_history(self):
        t=self.create(self.device()).json()
        for action,state in [('review','IN_REVIEW'),('await_evidence','AWAITING_EVIDENCE'),('review','IN_REVIEW'),('record_simulated_resolution','SIMULATED_RESOLVED'),('reopen','OPEN')]:
            r=self.update(t,action); self.assertEqual(r.status_code,200); self.assertEqual(r.json()['status'],state)
        self.assertEqual(len(r.json()['history']),6)
    def test_invalid_transition(self):
        t=self.create(self.device()).json(); self.assertEqual(self.update(t,'record_simulated_resolution').status_code,409); self.assertEqual(self.update(t,'unlock').status_code,422)
    def test_no_device_state_mutation(self):
        d=self.device(); self.client.post('/api/devices/'+d['id']+'/simulate',auth=self.admin,json={'action':'lock'}); t=self.create(d,'permanent_release').json(); self.update(t,'review'); r=self.update(t,'record_simulated_resolution').json(); self.assertFalse(r['actual_release_verified']); self.assertEqual(self.client.get('/api/mobile/status',headers=self.headers(d)).json()['state'],'SIMULATED_LOCKED')
    def test_reopen_conflict(self):
        d=self.device(); t=self.create(d).json(); self.update(t,'review'); self.update(t,'record_simulated_resolution'); other=self.create(d).json(); self.assertNotEqual(t['id'],other['id']); self.assertEqual(self.update(t,'reopen').status_code,409)
    def test_no_sensitive_input(self):
        d=self.device(); r=self.create(d,notes='secret-payment-detail'); self.assertEqual(r.status_code,422); self.assertNotIn('secret-payment-detail',r.text); self.assertEqual(self.create(d,'unknown').status_code,422)
    def test_release_and_purge(self):
        d=self.device(); t=self.create(d).json(); self.client.post('/api/devices/'+d['id']+'/simulate',auth=self.admin,json={'action':'release'}); self.assertEqual(self.client.get('/api/mobile/support',headers=self.headers(d)).status_code,401); self.assertEqual(self.client.post('/api/lab/support',auth=self.admin,json={'device':d['id'],'category':'restoration'}).status_code,404); self.client.post('/api/lab/privacy/purge-released',auth=self.admin); self.assertEqual(self.client.get('/api/lab/support',auth=self.admin).json(),[])
        with app.conn() as c: self.assertEqual(c.execute('SELECT COUNT(*) FROM support_history').fetchone()[0],0)
    def test_expired_session(self):
        d=self.device()
        with app.conn() as c: c.execute('UPDATE mobile_sessions SET expires=0')
        self.assertEqual(self.create(d).status_code,401)
    def test_customer_cannot_update(self):
        d=self.device(); t=self.create(d).json(); self.assertEqual(self.client.post('/api/lab/support/'+t['id']+'/update',headers=self.headers(d),json={'action':'review'}).status_code,401)
    def test_migration_idempotent(self):
        t=self.create(self.device()).json(); app.init(); app.init(); self.assertEqual(self.client.get('/api/lab/support',auth=self.admin).json()[0]['id'],t['id'])
    def test_dashboard(self):
        r=self.client.get('/',auth=self.admin); self.assertIn('Local support tickets',r.text); self.assertIn('supportTickets',r.text)
