"""Final acceptance checks for the local simulation. No actual device actions."""
import tempfile, unittest, time
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
from fastapi.testclient import TestClient
import app

ROOT=Path(__file__).parent
NS='{http://schemas.android.com/apk/res/android}'

class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old_db=app.DB
        app.DB=Path(self.tmp.name)/'db'; app.init()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(setattr,app,'DB',self.old_db)
        self.client=TestClient(app.app); self.admin=('admin',app.ADMIN_PASSWORD)
    def token(self):
        return self.client.post('/api/tokens',auth=self.admin).json()['url'].split('#')[1]
    def test_qr_expiry_boundary(self):
        with patch('app.time.time',return_value=1000): t=self.token()
        with patch('app.time.time',return_value=1600):
            r=self.client.post('/api/mobile/enroll',json={'token':t,'label':'Fixture','consent':True})
        self.assertEqual(r.status_code,400)
    def test_expired_identity_cleanup(self):
        with app.conn() as c:
            c.execute("INSERT INTO devices VALUES ('fixture','Dummy','ACTIVE')")
            c.execute("INSERT INTO lab_identities VALUES ('fixture','placeholder',0)")
            c.execute("INSERT INTO lab_challenges VALUES ('fixture','renew','placeholder',?)",(int(time.time())+60,))
            c.execute("INSERT INTO mobile_sessions VALUES ('placeholder','fixture',?)",(int(time.time())+60,))
        app.init(); app.init()
        with app.conn() as c:
            for table in ('lab_identities','lab_challenges','mobile_sessions'):
                self.assertEqual(c.execute('SELECT count(*) FROM '+table).fetchone()[0],0)
    def test_android_manifest_minimal_permissions(self):
        manifest=ET.parse(ROOT/'android/app/src/main/AndroidManifest.xml').getroot()
        self.assertEqual({p.get(NS+'name') for p in manifest.findall('uses-permission')},{'android.permission.INTERNET','android.permission.CAMERA'})
        self.assertFalse(manifest.findall('.//receiver'))
        self.assertFalse(manifest.findall('.//service'))
        self.assertEqual(manifest.find('application').get(NS+'allowBackup'),'false')
    def test_debug_only_loopback_configuration(self):
        build=(ROOT/'android/app/build.gradle.kts').read_text()
        self.assertIn('withBuildType("release")',build); self.assertIn('it.enable = false',build)
        main=ET.parse(ROOT/'android/app/src/main/res/xml/network_security_config.xml').getroot()
        debug=ET.parse(ROOT/'android/app/src/debug/res/xml/network_security_config.xml').getroot()
        self.assertEqual(main.find('base-config').get('cleartextTrafficPermitted'),'false')
        self.assertEqual(debug.find('base-config').get('cleartextTrafficPermitted'),'false')
        self.assertEqual([d.text for d in debug.findall('.//domain')],['127.0.0.1'])
    def test_provider_fixtures_no_real_control(self):
        r=self.client.get('/api/lab/providers',auth=self.admin).json()
        self.assertFalse(r['live_integration']); self.assertFalse(r['network_calls']); self.assertFalse(r['real_control'])
        for scenario in r['scenarios']:
            result=self.client.post('/api/lab/providers/preview',auth=self.admin,json={'scenario':scenario}).json()
            self.assertFalse(result['real_control']); self.assertIsNone(result['confirmed_real_device_status'])
