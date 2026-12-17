import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
import app
from oem_acceptance import acceptance_report, CHECKS

class OemAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.tmp.name) / 'test.sqlite3'
        app.init()
        self.client = TestClient(app.app)
        self.auth = ('admin', app.ADMIN_PASSWORD)
        self.url = '/api/lab/provider-eligibility'

    def tearDown(self):
        self.client.close()
        app.DB = self.old
        self.tmp.cleanup()

    def test_gate_is_blocked(self):
        r = acceptance_report()
        self.assertEqual(r['decision'], 'BLOCKED_UNVERIFIED')
        self.assertFalse(r['production_ready'])
        self.assertFalse(r['real_control'])
        self.assertFalse(r['live_provider'])

    def test_all_required_checks_unverified(self):
        r = acceptance_report()
        self.assertEqual(r['verified_count'], 0)
        self.assertEqual(r['required_count'], len(CHECKS))
        self.assertEqual(len({c['id'] for c in r['checks']}), len(CHECKS))
        self.assertTrue(all(c['status'] == 'NOT_VERIFIED' for c in r['checks']))

    def test_qr_not_system_provisioning(self):
        r = acceptance_report()['enrollment']
        self.assertEqual(r['current_lab_qr'], 'APPLICATION_ONLY')
        self.assertEqual(r['oem_enrollment'], 'NOT_VERIFIED')
        self.assertEqual(r['enterprise_financing_route'], 'PROHIBITED_BY_PROVIDER_POLICY')

    def test_authenticated_report(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        r = self.client.get(self.url, auth=self.auth)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['acceptance'], acceptance_report())

    def test_no_approval_write(self):
        r = self.client.post(self.url, auth=self.auth, json={'production_ready': True})
        self.assertEqual(r.status_code, 405)
        self.assertFalse(self.client.get(self.url, auth=self.auth).json()['acceptance']['production_ready'])

    def test_query_cannot_change_approval(self):
        r = self.client.get(self.url, auth=self.auth, params={'approved': 'true', 'real_control': 'true'})
        self.assertEqual(r.json()['acceptance'], acceptance_report())

    def test_report_not_shared_mutable(self):
        r = acceptance_report()
        r['checks'][0]['status'] = 'VERIFIED'
        r['enrollment']['oem_enrollment'] = 'VERIFIED'
        self.assertEqual(acceptance_report()['checks'][0]['status'], 'NOT_VERIFIED')
        self.assertEqual(acceptance_report()['enrollment']['oem_enrollment'], 'NOT_VERIFIED')

    def test_no_device_or_event_mutation(self):
        urls = ['/api/devices', '/api/events']
        before = [self.client.get(u, auth=self.auth).json() for u in urls]
        self.client.get(self.url, auth=self.auth)
        self.assertEqual(before, [self.client.get(u, auth=self.auth).json() for u in urls])
