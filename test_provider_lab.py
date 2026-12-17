import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import app

class ProviderLabTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); app.DB=Path(self.tmp.name)/'db'; app.init()
        self.client=TestClient(app.app); self.admin=('admin',app.ADMIN_PASSWORD)
    def tearDown(self): self.tmp.cleanup()
    def preview(self, scenario, **extra):
        return self.client.post('/api/lab/providers/preview',auth=self.admin,json={'scenario':scenario,**extra})
    def test_admin_required(self):
        self.assertEqual(self.client.get('/api/lab/providers').status_code,401)
        self.assertEqual(self.client.post('/api/lab/providers/preview',json={'scenario':'release'}).status_code,401)
    def test_readiness_is_fail_closed(self):
        j=self.client.get('/api/lab/providers',auth=self.admin).json()
        self.assertFalse(j['real_control']); self.assertFalse(j['live_integration']); self.assertFalse(j['network_calls'])
        self.assertTrue(all(p['eligibility']=='UNVERIFIED' for p in j['providers']))
    def test_every_fixture_is_synthetic(self):
        scenarios=self.client.get('/api/lab/providers',auth=self.admin).json()['scenarios']
        for s in scenarios:
            with self.subTest(s=s):
                j=self.preview(s).json(); self.assertEqual(j['mode'],'OFFLINE_FIXTURES_ONLY'); self.assertIsNone(j['confirmed_real_device_status']); self.assertFalse(j['real_control'])
    def test_unknown_and_real_target_rejected(self):
        self.assertEqual(self.preview('lock').status_code,422)
        self.assertEqual(self.preview('release',device='real-phone').status_code,422)
        self.assertEqual(self.preview('enrollment',credentials='secret').status_code,422)
        self.assertEqual(self.preview('enrollment',live=True).status_code,422)
    def test_stale_and_unavailable_not_confirmed(self):
        for s in ('stale_status','provider_unavailable','wrongful_restriction'):
            self.assertEqual(self.preview(s).json()['interpreted_status'],'UNKNOWN')
    def test_release_and_restoration_distinct(self):
        self.assertEqual(self.preview('release').json()['interpreted_status'],'RELEASE_CONFIRMED')
        self.assertEqual(self.preview('restoration').json()['interpreted_status'],'ACCESS_RESTORED')
    def test_fixture_never_mutates_enrolled_device(self):
        t=self.client.post('/api/tokens',auth=self.admin).json()['url'].split('#')[1]
        self.client.post('/api/enroll',json={'token':t,'label':'Dummy','consent':True})
        before=self.client.get('/api/devices',auth=self.admin).json()
        events=self.client.get('/api/events',auth=self.admin).json()
        self.preview('release');self.preview('wrongful_restriction')
        self.assertEqual(self.client.get('/api/devices',auth=self.admin).json(),before)
        self.assertEqual(self.client.get('/api/events',auth=self.admin).json(),events)
    def test_no_outbound_connections(self):
        with patch('socket.create_connection',side_effect=AssertionError('outbound network forbidden')):
            self.assertEqual(self.preview('enrollment').status_code,200)
    def test_cross_origin_rejected(self):
        r=self.client.post('/api/lab/providers/preview',auth=self.admin,json={'scenario':'release'},headers={'Origin':'https://example.org'})
        self.assertEqual(r.status_code,403)
