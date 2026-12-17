"""Exercise the local API contract consumed by the native support screen."""
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
import app

class CustomerAppContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.tmp.name) / 'demo.db'
        app.init()
        self.client = TestClient(app.app)
        self.admin = ('admin', app.ADMIN_PASSWORD)
    def tearDown(self):
        self.client.close()
        app.DB = self.old
        self.tmp.cleanup()
    def enroll(self):
        token = self.client.post('/api/tokens', auth=self.admin).json()['url'].split('#')[1]
        response = self.client.post('/api/mobile/enroll', json={'token': token, 'label': 'Fixture', 'consent': True})
        self.assertEqual(response.status_code, 200)
        return response.json()
    def headers(self, device):
        return {'Authorization': 'Bearer ' + device['session']}
    def test_native_contract_categories_and_history(self):
        d = self.enroll(); headers = self.headers(d)
        self.assertEqual(self.client.get('/api/mobile/support', headers=headers).json(), [])
        ids = set()
        for category in ('restoration', 'payment_dispute', 'permanent_release'):
            result = self.client.post('/api/mobile/support', headers=headers, json={'category': category})
            self.assertEqual(result.status_code, 200)
            t = result.json(); ids.add(t['id'])
            self.assertEqual(t['device'], d['id']); self.assertEqual(t['category'], category)
            self.assertEqual(t['mode'], 'SIMULATION_ONLY'); self.assertFalse(t['actual_restoration_verified']); self.assertFalse(t['actual_release_verified'])
            self.assertEqual([x['status'] for x in t['history']], ['OPEN'])
        self.assertEqual(len(ids), 3)
        self.assertEqual({x['id'] for x in self.client.get('/api/mobile/support', headers=headers).json()}, ids)
    def test_native_retry_and_no_device_state_change(self):
        d = self.enroll(); h = self.headers(d); payload = {'category': 'permanent_release'}
        t = self.client.post('/api/mobile/support', headers=h, json=payload).json()
        self.assertEqual(self.client.post('/api/mobile/support', headers=h, json=payload).json()['id'], t['id'])
        for action in ('review','record_simulated_resolution'):
            r = self.client.post('/api/lab/support/'+t['id']+'/update', auth=self.admin, json={'action':action})
            self.assertEqual(r.status_code, 200)
        t = self.client.get('/api/mobile/support', headers=h).json()[0]
        self.assertEqual(t['status'], 'SIMULATED_RESOLVED'); self.assertFalse(t['actual_release_verified'])
        self.assertEqual(self.client.get('/api/mobile/status', headers=h).json()['state'], 'ACTIVE')
    def test_no_customer_payment_endpoint_or_staff_access(self):
        d = self.enroll(); h = self.headers(d)
        self.assertEqual(self.client.get('/api/mobile/payments', headers=h).status_code, 404)
        self.assertEqual(self.client.get('/api/lab/support', headers=h).status_code, 401)
    def test_customer_history_revoked_after_release(self):
        d = self.enroll(); h = self.headers(d)
        self.client.post('/api/mobile/support', headers=h, json={'category':'restoration'})
        self.client.post('/api/devices/'+d['id']+'/simulate', auth=self.admin, json={'action':'release'})
        self.assertEqual(self.client.get('/api/mobile/support', headers=h).status_code, 401)
        self.assertEqual(self.client.post('/api/mobile/support', headers=h, json={'category':'restoration'}).status_code, 401)
