import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import app

class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); app.DB=Path(self.tmp.name)/'db'; app.init()
        self.client=TestClient(app.app); self.admin=('admin',app.ADMIN_PASSWORD)
    def tearDown(self): self.tmp.cleanup()
    def preview(self, scenario, **extra):
        return self.client.post('/api/lab/lifecycle/preview',auth=self.admin,json={'scenario':scenario,**extra})
    def timeline(self,s): return self.preview(s).json()['timeline']
    def test_admin(self):
        self.assertEqual(self.client.get('/api/lab/lifecycle').status_code,401)
        self.assertEqual(self.client.post('/api/lab/lifecycle/preview',json={'scenario':'offline'}).status_code,401)
    def test_all_synthetic(self):
        for s in self.client.get('/api/lab/lifecycle',auth=self.admin).json()['scenarios']:
            j=self.preview(s).json(); self.assertFalse(j['real_control']); self.assertFalse(j['network_calls']); self.assertIsNone(j['actual_device_status'])
    def test_confirmation_distinct(self):
        t=self.timeline('confirmed_cycle'); self.assertEqual(t[1]['confirmed'],'ACTIVE'); self.assertEqual(t[1]['operation'],'PENDING'); self.assertEqual(t[2]['confirmed'],'RESTRICTED'); self.assertEqual(t[-1]['confirmed'],'ACTIVE')
    def test_duplicate(self):
        t=self.timeline('duplicate_request'); self.assertEqual(sum(x['event']=='SYNTHETIC_REQUEST' for x in t),1); self.assertEqual(t[2]['event'],'DUPLICATE_IGNORED')
    def test_offline(self):
        t=self.timeline('offline'); self.assertEqual(t[2]['operation'],'UNKNOWN'); self.assertEqual(t[2]['confirmed'],'ACTIVE'); self.assertEqual(t[-1]['confirmed'],'ACTIVE')
    def test_failure(self):
        t=self.timeline('provider_failure'); self.assertEqual(t[2]['operation'],'FAILED'); self.assertEqual(t[2]['confirmed'],'ACTIVE'); self.assertEqual(t[-1]['operation'],'CONFIRMED')
    def test_stale(self):
        t=self.timeline('stale_confirmation'); self.assertEqual(t[-2]['event'],'STALE_REPORT_IGNORED'); self.assertEqual(t[-1]['confirmed'],'ACTIVE')
    def test_dispute(self):
        t=self.timeline('dispute_restoration'); self.assertTrue(t[-1]['disputed']); self.assertEqual(t[4]['event'],'REQUEST_BLOCKED'); self.assertEqual(t[-1]['confirmed'],'ACTIVE')
    def test_release_terminal(self):
        t=self.timeline('permanent_release'); self.assertEqual(t[-1]['event'],'REQUEST_BLOCKED'); self.assertEqual(t[-1]['confirmed'],'RELEASED')
    def test_review_required(self):
        t=self.timeline('missing_review'); self.assertEqual(t[-1]['event'],'REQUEST_BLOCKED'); self.assertEqual(t[-1]['confirmed'],'ACTIVE')
    def test_target_and_unknown_rejected(self):
        for extra in ({'device':'phone'},{'live':True},{'credentials':'secret'},{'approved':True}): self.assertEqual(self.preview('offline',**extra).status_code,422)
        self.assertEqual(self.preview('other').status_code,422)
    def test_isolation(self):
        token=self.client.post('/api/tokens',auth=self.admin).json()['url'].split('#')[1]
        self.client.post('/api/enroll',json={'token':token,'label':'Test','consent':True})
        before=self.client.get('/api/devices',auth=self.admin).json(); events=self.client.get('/api/events',auth=self.admin).json()
        with patch('socket.create_connection',side_effect=AssertionError('no network')): self.preview('confirmed_cycle')
        self.assertEqual(self.client.get('/api/devices',auth=self.admin).json(),before); self.assertEqual(self.client.get('/api/events',auth=self.admin).json(),events)
    def test_cross_origin(self):
        self.assertEqual(self.client.post('/api/lab/lifecycle/preview',auth=self.admin,json={'scenario':'offline'},headers={'Origin':'https://example.org'}).status_code,403)
