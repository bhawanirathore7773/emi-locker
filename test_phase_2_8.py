import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from support_backend.service import create_app, add_fixture_member, connection, digest
from support_backend.backup import copy_database


class FinalIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'support.sqlite3'
        self.client = TestClient(create_app(self.path))
        self.addCleanup(self.client.close)
        self.a = add_fixture_member(self.path, 'LAB-A', 'admin')
        self.b = add_fixture_member(self.path, 'LAB-B', 'admin')
        self.agent = add_fixture_member(self.path, 'LAB-A', 'agent')

    def headers(self, token):
        return {'Authorization': 'Bearer ' + token}

    def post(self, path, data, token=None):
        return self.client.post(path, json=data, headers=self.headers(token or self.agent))

    def payment(self):
        r = self.post('/support/payments', {'reference':'LAB-PAY-FINAL', 'amount_paise':300000})
        self.assertEqual(r.status_code, 201)
        return r.json()['id']

    def linked(self):
        p = self.payment()
        r = self.post(f'/support/payments/{p}/request-support', {'category':'restoration'})
        self.assertEqual(r.status_code, 200)
        return p, r.json()['support_requests'][0]['ticket']

    def member_id(self, token):
        with connection(self.path) as c:
            return c.execute('SELECT id FROM members WHERE token_hash=?',(digest(token),)).fetchone()[0]

    def rejects_corruption(self):
        dest = self.path.with_name('rejected.sqlite3')
        with self.assertRaises(ValueError): copy_database(self.path, dest)
        self.assertFalse(dest.exists())
        with self.assertRaises(ValueError): create_app(self.path)

    def test_ticket_owner_cross_tenant(self):
        _, t = self.linked()
        with connection(self.path) as c: c.execute('UPDATE tickets SET owner=? WHERE id=?',(self.member_id(self.b),t))
        self.rejects_corruption()

    def test_payment_owner_cross_tenant(self):
        p = self.payment()
        with connection(self.path) as c: c.execute('UPDATE payment_fixtures SET owner=? WHERE id=?',(self.member_id(self.b),p))
        self.rejects_corruption()

    def test_history_actor_cross_tenant(self):
        p = self.payment()
        with connection(self.path) as c: c.execute('UPDATE payment_history SET actor=? WHERE payment=?',(self.member_id(self.b),p))
        self.rejects_corruption()

    def test_link_owner_mismatch(self):
        _, t = self.linked()
        with connection(self.path) as c: c.execute('UPDATE tickets SET owner=? WHERE id=?',(self.member_id(self.a),t))
        self.rejects_corruption()

    def test_link_category_mismatch(self):
        _, t = self.linked()
        with connection(self.path) as c: c.execute("UPDATE tickets SET category='payment_dispute' WHERE id=?",(t,))
        self.rejects_corruption()

    def test_unrelated_database_rejected_without_schema_mutation(self):
        p = self.path.with_name('unrelated.sqlite3')
        with connection(p) as c: c.execute('CREATE TABLE unrelated(id INT)')
        with self.assertRaises(ValueError): create_app(p)
        with connection(p) as c: self.assertEqual([r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")],['unrelated'])

    def test_no_cache(self):
        for headers in ({}, self.headers(self.agent)):
            r = self.client.get('/support/payments', headers=headers)
            self.assertEqual(r.headers['cache-control'],'no-store')
            self.assertEqual(r.headers['x-content-type-options'],'nosniff')

    def test_oversize_body(self):
        r = self.client.post('/support/payments', content='x'*16385, headers=self.headers(self.agent))
        self.assertEqual(r.status_code,413)
        self.assertEqual(r.headers['cache-control'],'no-store')

    def test_end_to_end_restore(self):
        p,t=self.linked()
        self.assertEqual(self.post(f'/support/payments/{p}/reconcile',{'fixture_evidence':'matching_demo_receipt'},self.a).status_code,200)
        self.assertEqual(self.post(f'/support/tickets/{t}/update',{'action':'review'}).status_code,200)
        self.assertEqual(self.post(f'/support/tickets/{t}/update',{'action':'record_simulated_resolution'},self.a).status_code,200)
        backup=copy_database(self.path,self.path.with_name('backup.sqlite3'))
        restored=copy_database(backup,self.path.with_name('restored.sqlite3'))
        with TestClient(create_app(restored)) as client:
            for tok in (self.a,self.agent,self.b): self.assertEqual(client.get('/support/payments',headers=self.headers(tok)).status_code,401)
            fresh=add_fixture_member(restored,'LAB-A','admin')
            data=client.get('/support/payments',headers=self.headers(fresh)).json()[0]
            self.assertEqual(data['id'],p)
            self.assertEqual(data['status'],'SIMULATED_MATCHED')
            self.assertEqual(data['support_requests'][0]['status'],'SIMULATED_RESOLVED')
            self.assertFalse(data['actual_payment_verified'])
            self.assertFalse(data['actual_restoration_verified'])
        self.assertEqual(self.client.get('/support/payments',headers=self.headers(self.a)).status_code,200)
