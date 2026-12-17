import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import app
from compatibility import FAMILIES
from provider_eligibility import report

class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.previous=app.DB
        app.DB=Path(self.tmp.name)/'test.sqlite3'; app.init()
        self.client=TestClient(app.app); self.auth=('admin',app.ADMIN_PASSWORD)
    def tearDown(self):
        self.client.close(); app.DB=self.previous; self.tmp.cleanup()
    def get(self): return self.client.get('/api/lab/provider-eligibility',auth=self.auth)
    def test_requires_auth(self): self.assertEqual(self.client.get('/api/lab/provider-eligibility').status_code,401)
    def test_only_get(self): self.assertEqual(self.client.post('/api/lab/provider-eligibility',auth=self.auth,json={'approved':True}).status_code,405)
    def test_fail_closed(self):
        j=self.get().json(); self.assertEqual(j['mode'],'READ_ONLY_RESEARCH'); self.assertFalse(j['real_control']); self.assertFalse(j['live_integration']); self.assertFalse(j['network_calls'])
    def test_all_families_unverified(self):
        rows=self.get().json()['families']; self.assertEqual(set(FAMILIES.values())|{'Other / unknown'},{f['family'] for f in rows}); self.assertTrue(all(f['model_eligibility']=='UNVERIFIED' and not f['real_control'] for f in rows))
    def test_prohibited_routes(self):
        rows={r['name']:r for r in report()['routes']}; self.assertEqual(rows['Android Management API']['finding'],'FINANCING_USE_PROHIBITED'); self.assertEqual(rows['Android zero-touch']['finding'],'FINANCING_USE_PROHIBITED')
    def test_program_not_approval(self):
        rows=report()['routes']; self.assertTrue(all(r['approval'] in ('NOT_VERIFIED','NOT_APPLICABLE') for r in rows))
    def test_all_review_items_pending(self): self.assertTrue(all(r['status']=='NOT_VERIFIED' for r in self.get().json()['review_items']))
    def test_source_links(self):
        j=report(); self.assertTrue(all(s.startswith('https://') for s in j['sources'].values())); self.assertTrue(all(k in j['sources'] for r in j['routes'] for k in r['sources']))
    def test_no_network(self):
        with patch('socket.create_connection',side_effect=AssertionError('network forbidden')): self.assertEqual(self.get().status_code,200)
    def test_does_not_mutate(self):
        before=self.client.get('/api/devices',auth=self.auth).json(); events=self.client.get('/api/events',auth=self.auth).json(); self.get(); self.assertEqual(self.client.get('/api/devices',auth=self.auth).json(),before); self.assertEqual(self.client.get('/api/events',auth=self.auth).json(),events)
    def test_fresh_report_not_shared(self):
        a=report(); a['sources'].clear(); a['families'][0]['real_control']=True; self.assertTrue(report()['sources']); self.assertFalse(report()['families'][0]['real_control'])
