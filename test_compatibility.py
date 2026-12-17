import unittest, tempfile, sqlite3
from pathlib import Path
from fastapi.testclient import TestClient
import app

class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); app.DB=Path(self.temp.name)/'test.db'; app.init()
        self.client=TestClient(app.app); self.admin=('admin',app.ADMIN_PASSWORD)
        self.profile=dict(manufacturer='Samsung',brand='samsung',model='Lab model',android_release='14',sdk=34,device_lock_feature=True,share_consent=True)
    def tearDown(self): self.temp.cleanup()
    def token(self): return self.client.post('/api/tokens',auth=self.admin).json()['url'].split('#')[1]
    def enroll(self, profile=None, token=None):
        data=dict(token=token or self.token(),label='Test',consent=True)
        if profile is not None: data['profile']=profile
        return self.client.post('/api/mobile/enroll',json=data)
    def devices(self): return self.client.get('/api/devices',auth=self.admin).json()
    def headers(self,d): return {'Authorization':'Bearer '+d['session']}
    def test_present_never_authorized(self):
        d=self.enroll(self.profile).json(); c=d['compatibility']; self.assertEqual(c['framework'],'REPORTED_PRESENT'); self.assertEqual(c['eligibility'],'UNVERIFIED'); self.assertFalse(c['real_control']); self.assertEqual(c['family'],'Samsung')
        self.assertEqual(self.devices()[0]['profile']['sdk'],34)
    def test_absent_not_blanket_unsupported(self):
        d=self.enroll(dict(self.profile,device_lock_feature=False,brand='redmi')).json(); self.assertEqual(d['compatibility']['framework'],'REPORTED_ABSENT'); self.assertEqual(d['compatibility']['eligibility'],'UNVERIFIED')
    def test_optional_no_metadata(self):
        d=self.enroll().json(); self.assertEqual(d['compatibility']['framework'],'NOT_REPORTED'); self.assertIsNone(self.devices()[0]['profile'])
    def test_consent_rejection_does_not_consume_qr(self):
        t=self.token(); self.assertEqual(self.enroll(dict(self.profile,share_consent=False),t).status_code,400); self.assertEqual(self.enroll(self.profile,t).status_code,200)
    def test_extra_fields_and_invalid_values_rejected(self):
        for bad in [dict(self.profile,imei='123'),dict(self.profile,eligibility='APPROVED'),dict(self.profile,sdk='34'),dict(self.profile,device_lock_feature='true'),dict(self.profile,model='x'*97),dict(self.profile,model='abc\nxyz')]:
            self.assertEqual(self.enroll(bad).status_code,422)
    def test_status_isolation(self):
        a=self.enroll(self.profile).json(); b=self.enroll().json(); self.assertEqual(self.client.get('/api/mobile/status',headers=self.headers(a)).json()['compatibility']['framework'],'REPORTED_PRESENT'); self.assertEqual(self.client.get('/api/mobile/status',headers=self.headers(b)).json()['compatibility']['framework'],'NOT_REPORTED')
    def test_release_removes_profile(self):
        a=self.enroll(self.profile).json(); self.client.post('/api/devices/'+a['id']+'/simulate',auth=self.admin,json={'action':'release'}); self.assertIsNone(self.devices()[0]['profile'])
    def test_disconnect_removes_profile(self):
        a=self.enroll(self.profile).json(); self.client.post('/api/mobile/disconnect',headers=self.headers(a)); self.assertIsNone(self.devices()[0]['profile'])
    def test_catalogue_auth(self):
        self.assertEqual(self.client.get('/api/compatibility/catalogue').status_code,401); r=self.client.get('/api/compatibility/catalogue',auth=self.admin).json(); self.assertIn('Samsung',r['families']); self.assertEqual(r['eligibility'],'UNVERIFIED')
    def test_existing_database_migration(self):
        with app.conn() as c:
            c.execute('DROP TABLE device_profiles'); c.execute("INSERT INTO devices VALUES ('old','Existing','ACTIVE')")
        app.init(); self.assertEqual(self.devices()[0]['compatibility']['framework'],'NOT_REPORTED'); self.assertEqual(self.enroll(self.profile).status_code,200)
