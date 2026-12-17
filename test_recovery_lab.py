import tempfile, unittest, time
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import app

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); app.DB=Path(self.tmp.name)/'db'; app.init()
        self.client=TestClient(app.app); self.admin=('admin',app.ADMIN_PASSWORD)
    def tearDown(self): self.tmp.cleanup()
    def preview(self, scenario, **extra):
        return self.client.post('/api/lab/recovery/preview',auth=self.admin,json={'scenario':scenario,**extra})
    def last(self, scenario): return self.preview(scenario).json()['timeline'][-1]
    def enroll(self):
        t=self.client.post('/api/tokens',auth=self.admin).json()['url'].split('#')[1]
        return self.client.post('/api/mobile/enroll',json={'token':t,'label':'Recovery fixture','consent':True}).json()
    def status(self, d): return self.client.get('/api/mobile/status',headers={'Authorization':'Bearer '+d['session']})
    def test_auth(self):
        self.assertEqual(self.client.get('/api/lab/recovery').status_code,401)
        self.assertEqual(self.client.post('/api/lab/recovery/preview',json={'scenario':'lost_key'}).status_code,401)
    def test_all_fixtures_are_synthetic(self):
        scenarios=self.client.get('/api/lab/recovery',auth=self.admin).json()['scenarios']
        self.assertEqual(len(scenarios),8)
        for s in scenarios:
            with self.subTest(s=s):
                j=self.preview(s).json(); self.assertFalse(j['real_control']); self.assertFalse(j['network_calls']); self.assertFalse(j['support_case_created']); self.assertIsNone(j['actual_device_status'])
    def test_offline_not_default(self):
        t=self.preview('offline_customer').json()['timeline']; self.assertEqual(t[0]['synthetic_state'],'UNKNOWN'); self.assertEqual(t[-1]['synthetic_state'],'ACTIVE')
    def test_payment_pending_not_restored(self):
        t=self.preview('payment_restoration').json()['timeline']; self.assertEqual(t[1]['synthetic_state'],'UNKNOWN'); self.assertEqual(t[-1]['synthetic_state'],'ACTIVE')
    def test_provider_unavailable_unknown(self): self.assertEqual(self.last('provider_unavailable')['synthetic_state'],'UNKNOWN')
    def test_renewal_not_status_confirmation(self): self.assertEqual(self.last('expired_session')['synthetic_state'],'UNKNOWN')
    def test_release_unconfirmed(self): self.assertEqual(self.last('release_unconfirmed')['synthetic_state'],'UNKNOWN')
    def test_release_confirmed_terminal(self): self.assertEqual(self.last('release_confirmed')['synthetic_state'],'RELEASED')
    def test_dispute_restoration(self): self.assertEqual(self.last('wrongful_restriction')['synthetic_state'],'ACTIVE')
    def test_lost_key_no_bypass(self): self.assertEqual(self.last('lost_key')['event'],'REVIEW_REQUIRED')
    def test_no_targets_or_credentials(self):
        for extra in ({'device':'test'},{'credentials':'secret'},{'live':True},{'payment_verified':True}): self.assertEqual(self.preview('lost_key',**extra).status_code,422)
        self.assertEqual(self.preview('other').status_code,422)
    def test_cross_origin(self): self.assertEqual(self.client.post('/api/lab/recovery/preview',auth=self.admin,json={'scenario':'lost_key'},headers={'Origin':'https://example.org'}).status_code,403)
    def test_isolation(self):
        d=self.enroll(); before=self.client.get('/api/devices',auth=self.admin).json(); events=self.client.get('/api/events',auth=self.admin).json()
        with patch('socket.create_connection',side_effect=AssertionError('network prohibited')): self.preview('release_confirmed')
        self.assertEqual(self.client.get('/api/devices',auth=self.admin).json(),before); self.assertEqual(self.client.get('/api/events',auth=self.admin).json(),events); self.assertEqual(self.status(d).status_code,200)
    def test_release_revokes_legacy_sessions_and_is_terminal(self):
        a=self.enroll(); b=self.enroll(); path=f"/api/devices/{a['id']}/simulate"
        self.assertEqual(self.client.post(path,auth=self.admin,json={'action':'release'}).status_code,200)
        self.assertEqual(self.status(a).status_code,401); self.assertEqual(self.status(b).status_code,200)
        self.assertEqual(self.client.post(path,auth=self.admin,json={'action':'lock'}).status_code,409)
        with app.conn() as c: self.assertEqual(c.execute('SELECT COUNT(*) FROM mobile_sessions WHERE device=?',(a['id'],)).fetchone()[0],0)
    def test_previous_release_migration(self):
        a=self.enroll(); b=self.enroll()
        with app.conn() as c: c.execute("UPDATE devices SET state='RELEASED' WHERE id=?",(a['id'],))
        self.assertEqual(self.status(a).status_code,401); app.init(); app.init()
        with app.conn() as c: self.assertEqual(c.execute('SELECT COUNT(*) FROM mobile_sessions WHERE device=?',(a['id'],)).fetchone()[0],0)
        self.assertEqual(self.status(b).status_code,200)
    def test_session_expiry_boundary(self):
        a=self.enroll(); now=int(time.time())
        with app.conn() as c: c.execute('UPDATE mobile_sessions SET expires=? WHERE device=?',(now,a['id']))
        with patch('app.time.time',return_value=now): self.assertEqual(self.status(a).status_code,401)
