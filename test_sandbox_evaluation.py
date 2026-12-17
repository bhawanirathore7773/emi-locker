import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import app
from sandbox_evaluation import SCENARIOS, readiness, evaluate

class SandboxTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.prev=app.DB
        app.DB=Path(self.tmp.name)/'db'; app.init()
        self.client=TestClient(app.app); self.admin=('admin',app.ADMIN_PASSWORD)
    def tearDown(self):
        self.client.close(); app.DB=self.prev; self.tmp.cleanup()
    def preview(self,s,**extra):
        return self.client.post('/api/lab/sandbox/preview',auth=self.admin,json={'scenario':s,**extra})
    def test_auth_get(self): self.assertEqual(self.client.get('/api/lab/sandbox').status_code,401)
    def test_auth_post(self): self.assertEqual(self.client.post('/api/lab/sandbox/preview',json={'scenario':'release_sample'}).status_code,401)
    def test_all_gates_unverified(self):
        j=self.client.get('/api/lab/sandbox',auth=self.admin).json(); self.assertEqual(set(j['scenarios']),set(SCENARIOS)); self.assertTrue(all(g['status']=='NOT_VERIFIED' for g in j['gates'])); self.assertFalse(j['vendor_sandbox_verified'])
    def test_all_samples(self):
        for s in SCENARIOS:
            with self.subTest(s=s):
                r=self.preview(s); self.assertEqual(r.status_code,200); j=r.json(); self.assertEqual(j['acceptance'],'NOT_VERIFIED'); self.assertIsNone(j['actual_device_status']); self.assertFalse(j['real_control']); self.assertFalse(j['network_calls']); self.assertFalse(j['vendor_sandbox_verified'])
    def test_unknown_and_extra_rejected(self):
        for args in [('real',{}),('release_sample',{'device_id':'phone'}),('enrollment_sample',{'credential':'secret'}),('release_sample',{'approved':True})]:
            r=self.preview(args[0],**args[1]); self.assertEqual(r.status_code,422); self.assertNotIn('secret',r.text)
    def test_error_outcomes(self):
        for s in ('timeout','malformed_response','access_denied','rate_limited','restoration_pending','release_pending'):
            self.assertEqual(self.preview(s).json()['interpretation'],'UNKNOWN')
    def test_release_distinct_from_restoration(self):
        self.assertEqual(evaluate('release_sample')['interpretation'],'SYNTHETIC_RELEASE'); self.assertEqual(evaluate('restoration_sample')['interpretation'],'SYNTHETIC_RESTORATION')
    def test_essential_access_and_dispute(self):
        for s in ('essential_access_missing','dispute','unsupported_model','enrollment_sample'): self.assertEqual(evaluate(s)['interpretation'],'REVIEW_REQUIRED')
    def test_no_network(self):
        with patch('socket.create_connection',side_effect=AssertionError('network forbidden')):
            for s in SCENARIOS: self.assertEqual(self.preview(s).status_code,200)
    def test_no_database_mutation(self):
        t=self.client.post('/api/tokens',auth=self.admin).json()['url'].split('#')[1]; self.client.post('/api/enroll',json={'token':t,'label':'Dummy','consent':True})
        before=app.DB.read_bytes()
        for s in SCENARIOS: self.preview(s)
        self.assertEqual(app.DB.read_bytes(),before)
    def test_cross_origin(self):
        r=self.client.post('/api/lab/sandbox/preview',auth=self.admin,json={'scenario':'release_sample'},headers={'Origin':'https://example.org'}); self.assertEqual(r.status_code,403)
    def test_fresh_readiness(self):
        r=readiness(); r['gates'][0]['status']='PASS'; self.assertEqual(readiness()['gates'][0]['status'],'NOT_VERIFIED')
