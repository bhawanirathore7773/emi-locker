"""Local support privacy and authentication regression tests."""
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from support_backend.service import create_app, add_fixture_member, connection, digest
from support_backend.backup import copy_database

class SupportSecurityAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'support.sqlite3'
        self.client = TestClient(create_app(self.path))
        self.addCleanup(self.client.close)
        self.admin = add_fixture_member(self.path, 'LAB-A', 'admin')
        self.other = add_fixture_member(self.path, 'LAB-B', 'admin')

    def headers(self):
        return {'Authorization': 'Bearer ' + self.admin}

    def test_duplicate_auth_rejected(self):
        for path in ('/support/tickets', '/support/payments'):
            for second in (self.admin, self.other, 'x'*43):
                with self.subTest(path=path, same=second==self.admin):
                    r=self.client.get(path, headers=[('Authorization','Bearer '+self.admin),('Authorization','Bearer '+second)])
                    self.assertEqual(r.status_code,401)
                    self.assertNotIn(self.admin,r.text)
                    self.assertEqual(r.headers['cache-control'],'no-store')

    def test_duplicate_auth_write_rejected(self):
        r=self.client.post('/support/tickets',json={'category':'restoration'},headers=[('Authorization','Bearer '+self.admin),('Authorization','Bearer '+self.other)])
        self.assertEqual(r.status_code,401)
        self.assertEqual(self.client.get('/support/tickets',headers=self.headers()).json(),[])

    def test_single_auth_accepted(self):
        self.assertEqual(self.client.get('/support/tickets',headers=self.headers()).status_code,200)

    def test_backup_rejects_nonfixture_and_removes_partial(self):
        with connection(self.path) as c:
            c.execute("INSERT INTO organizations VALUES ('NON-FIXTURE')")
        dest=self.path.with_name('copy.sqlite3')
        before=self.path.read_bytes()
        with self.assertRaises(ValueError): copy_database(self.path,dest)
        self.assertFalse(dest.exists())
        self.assertEqual(self.path.read_bytes(),before)

    def test_backup_rejects_invalid_payment_history(self):
        r=self.client.post('/support/payments',headers=self.headers(),json={'reference':'LAB-PAY-TEST','amount_paise':300000})
        self.assertEqual(r.status_code,201)
        with connection(self.path) as c:
            c.execute("UPDATE payment_history SET event='UNEXPECTED'")
        dest=self.path.with_name('copy.sqlite3')
        with self.assertRaises(ValueError): copy_database(self.path,dest)
        self.assertFalse(dest.exists())

    def test_backup_preserves_source_and_rotates_digest(self):
        self.client.post('/support/tickets',headers=self.headers(),json={'category':'restoration'})
        before=self.path.read_bytes()
        dest=copy_database(self.path,self.path.with_name('copy.sqlite3'))
        self.assertEqual(self.path.read_bytes(),before)
        self.assertNotIn(digest(self.admin).encode(),dest.read_bytes())
        self.assertNotIn(digest(self.other).encode(),dest.read_bytes())
        with TestClient(create_app(dest)) as restored:
            self.assertEqual(restored.get('/support/tickets',headers=self.headers()).status_code,401)
            fresh=add_fixture_member(dest,'LAB-A','admin')
            self.assertEqual(len(restored.get('/support/tickets',headers={'Authorization':'Bearer '+fresh}).json()),1)

    def test_backup_rejects_symlink(self):
        alias=self.path.with_name('alias.sqlite3')
        try: alias.symlink_to(self.path)
        except (OSError,NotImplementedError): self.skipTest('Symlink unavailable')
        dest=self.path.with_name('copy.sqlite3')
        with self.assertRaises(ValueError): copy_database(alias,dest)
        self.assertFalse(dest.exists())
