import tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fastapi.testclient import TestClient
from support_backend.service import create_app, add_fixture_member, connection
from support_backend.backup import copy_database

class PaymentReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'payments.sqlite3'
        self.client=TestClient(create_app(self.path)); self.admin=add_fixture_member(self.path,'LAB-A','admin'); self.agent=add_fixture_member(self.path,'LAB-A','agent'); self.other=add_fixture_member(self.path,'LAB-A','agent'); self.outside=add_fixture_member(self.path,'LAB-B','admin'); self.viewer=add_fixture_member(self.path,'LAB-A','viewer')
    def tearDown(self): self.client.close(); self.tmp.cleanup()
    def h(self,t): return {'Authorization':'Bearer '+t}
    def report(self,t=None,ref='LAB-PAY-ONE',amount=300000): return self.client.post('/support/payments',headers=self.h(t or self.agent),json={'reference':ref,'amount_paise':amount})
    def listing(self,t): return self.client.get('/support/payments',headers=self.h(t))
    def review(self,id,t=None,evidence='matching_demo_receipt'): return self.client.post(f'/support/payments/{id}/reconcile',headers=self.h(t or self.admin),json={'fixture_evidence':evidence})
    def support(self,id,t=None,category='restoration'): return self.client.post(f'/support/payments/{id}/request-support',headers=self.h(t or self.agent),json={'category':category})
    def test_auth_required(self): self.assertEqual(self.client.get('/support/payments').status_code,401)
    def test_report(self):
        r=self.report(); self.assertEqual(r.status_code,201); self.assertEqual(r.json()['status'],'REPORTED'); self.assertFalse(r.json()['actual_payment_verified'])
    def test_idempotent(self):
        a=self.report(); b=self.report(); self.assertEqual(b.status_code,200); self.assertEqual(a.json()['id'],b.json()['id']); self.assertEqual(len(b.json()['history']),1)
    def test_conflicting_amount(self): self.report(); self.assertEqual(self.report(amount=200000).status_code,409)
    def test_conflicting_owner(self): self.report(); self.assertEqual(self.report(t=self.other).status_code,409)
    def test_tenant_isolation(self):
        p=self.report().json()['id']; self.assertEqual(self.listing(self.outside).json(),[]); self.assertEqual(self.review(p,self.outside).status_code,404); self.assertEqual(self.support(p,self.outside).status_code,404); self.assertEqual(self.report(t=self.outside).status_code,201)
    def test_agent_isolation(self): p=self.report().json()['id']; self.assertEqual(self.listing(self.other).json(),[]); self.assertEqual(self.support(p,self.other).status_code,404)
    def test_viewer_read_only(self): p=self.report().json()['id']; self.assertEqual(len(self.listing(self.viewer).json()),1); self.assertEqual(self.report(t=self.viewer).status_code,403); self.assertEqual(self.review(p,self.viewer).status_code,403); self.assertEqual(self.support(p,self.viewer).status_code,403)
    def test_admin_only_review(self): self.assertEqual(self.review(self.report().json()['id'],self.agent).status_code,403)
    def test_matching(self):
        p=self.report().json()['id']; r=self.review(p).json(); self.assertEqual(r['status'],'SIMULATED_MATCHED'); self.assertFalse(r['actual_payment_verified']); self.assertFalse(r['actual_restoration_verified'])
    def test_mismatch(self): self.assertEqual(self.review(self.report(amount=1).json()['id']).json()['status'],'NEEDS_REVIEW')
    def test_missing(self): self.assertEqual(self.review(self.report().json()['id'],evidence='missing_demo_receipt').json()['status'],'NEEDS_REVIEW')
    def test_reversal(self): p=self.report().json()['id']; self.review(p); self.assertEqual(self.review(p,evidence='reversed_demo_receipt').json()['status'],'NEEDS_REVIEW')
    def test_duplicate_review(self): p=self.report().json()['id']; self.review(p); self.assertEqual(len(self.review(p).json()['history']),2)
    def test_validation(self):
        for amount in (0,-1,True,1.2,'300000',10000001): self.assertEqual(self.report(amount=amount).status_code,422)
        self.assertEqual(self.report(ref='real-account-secret').status_code,422)
        r=self.client.post('/support/payments',headers=self.h(self.agent),json={'reference':'LAB-PAY-X','amount_paise':1,'bank_account':'secret-data'}); self.assertEqual(r.status_code,422); self.assertNotIn('secret-data',r.text)
    def test_concurrent(self):
        with ThreadPoolExecutor(max_workers=4) as pool: rs=list(pool.map(lambda _: self.report(),range(4)))
        self.assertEqual(sorted(r.status_code for r in rs),[200,200,200,201]); self.assertEqual(len({r.json()['id'] for r in rs}),1)
    def test_support_independent(self):
        p=self.report(amount=1).json()['id']; a=self.support(p).json(); b=self.support(p).json(); self.assertEqual(a['support_requests'],b['support_requests']); self.assertEqual(len(b['history']),2); self.assertFalse(b['actual_restoration_verified']); self.assertEqual(b['status'],'REPORTED'); self.assertEqual(len(self.support(p,category='payment_dispute').json()['support_requests']),2)
    def test_support_status_history(self):
        p=self.report().json()['id']; t=self.support(p).json()['support_requests'][0]['ticket']; self.client.post(f'/support/tickets/{t}/update',headers=self.h(self.agent),json={'action':'review'}); self.client.post(f'/support/tickets/{t}/update',headers=self.h(self.admin),json={'action':'record_simulated_resolution'}); r=self.listing(self.agent).json()[0]; self.assertEqual(r['support_requests'][0]['status'],'SIMULATED_RESOLVED'); self.assertFalse(r['actual_restoration_verified'])
    def test_backup(self):
        p=self.report().json()['id']; self.support(p); backup=copy_database(self.path,self.path.with_name('backup.sqlite3'))
        with connection(backup) as c: self.assertEqual(c.execute('SELECT id FROM payment_fixtures').fetchone()[0],p); self.assertEqual(c.execute('SELECT count(*) FROM payment_support_links').fetchone()[0],1); self.assertIsNone(c.execute('PRAGMA foreign_key_check').fetchone())
    def test_migration(self):
        import sqlite3
        from support_backend.service import SCHEMA
        old=self.path.with_name('old.sqlite3'); c=sqlite3.connect(old); c.executescript(SCHEMA); c.execute("INSERT INTO organizations VALUES ('LAB-OLD')"); c.commit(); c.close(); create_app(old)
        with connection(old) as c: self.assertEqual(c.execute('SELECT id FROM organizations').fetchone()[0],'LAB-OLD'); self.assertEqual(c.execute('SELECT count(*) FROM payment_fixtures').fetchone()[0],0)
    def test_duplicate_review_after_support(self):
        p=self.report().json()['id']; self.review(p); self.support(p); self.assertEqual(len(self.review(p).json()['history']),3)
