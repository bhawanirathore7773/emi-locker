import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from support_backend.service import create_app, add_fixture_member, connection
from support_backend.migration_rehearsal import rehearse

class MigrationRehearsalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'fixtures.sqlite3'
        self.client=TestClient(create_app(self.path)); self.addCleanup(self.client.close)
        self.token=add_fixture_member(self.path,'LAB-A','admin')
        self.headers={'Authorization':'Bearer '+self.token}

    def payment(self):
        r=self.client.post('/support/payments',json={'reference':'LAB-PAY-REHEARSAL','amount_paise':300000},headers=self.headers)
        self.assertEqual(r.status_code,201)
        return r.json()['id']

    def test_snapshot_and_restore(self):
        p=self.payment()
        r=self.client.post(f'/support/payments/{p}/request-support',json={'category':'restoration'},headers=self.headers)
        self.assertEqual(r.status_code,200)
        before=self.path.read_bytes(); result=rehearse(self.path)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(result['counts']['payment_fixtures'],1)
        self.assertEqual(result['counts']['payment_support_links'],1)
        self.assertTrue(result['copied_credentials_invalidated'])
        self.assertFalse(result['production_ready'])
        self.assertNotIn(self.token,str(result)); self.assertNotIn(p,str(result))
        self.assertEqual(self.client.get('/support/payments',headers=self.headers).status_code,200)

    def test_missing_file_not_created(self):
        p=self.path.with_name('missing.sqlite3')
        with self.assertRaises(ValueError): rehearse(p)
        self.assertFalse(p.exists())

    def test_non_fixture_org_rejected(self):
        with connection(self.path) as c: c.execute("INSERT INTO organizations VALUES ('OTHER')")
        with self.assertRaises(ValueError): rehearse(self.path)

    def test_non_fixture_reference_rejected(self):
        self.payment()
        with connection(self.path) as c: c.execute("UPDATE payment_fixtures SET reference='OTHER'")
        with self.assertRaises(ValueError): rehearse(self.path)

    def test_bad_history_event_rejected(self):
        self.payment()
        with connection(self.path) as c: c.execute("UPDATE payment_history SET event='UNEXPECTED'")
        with self.assertRaises(ValueError): rehearse(self.path)

    def test_fractional_amount_rejected(self):
        self.payment()
        with connection(self.path) as c: c.execute('UPDATE payment_fixtures SET amount_paise=100.5')
        with self.assertRaises(ValueError): rehearse(self.path)

    def test_bad_status_rejected(self):
        self.client.post('/support/tickets',json={'category':'restoration'},headers=self.headers)
        with connection(self.path) as c: c.execute("UPDATE history SET status='UNEXPECTED'")
        with self.assertRaises(ValueError): rehearse(self.path)

    def test_cross_tenant_rejected(self):
        self.payment(); add_fixture_member(self.path,'LAB-B','agent')
        with connection(self.path) as c: c.execute("UPDATE payment_fixtures SET owner=(SELECT id FROM members WHERE org='LAB-B')")
        with self.assertRaises(ValueError): rehearse(self.path)
