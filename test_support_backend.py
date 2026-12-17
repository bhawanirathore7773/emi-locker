import tempfile, unittest
from pathlib import Path
from fastapi.testclient import TestClient
from support_backend.service import create_app,add_fixture_member,connection,digest
from support_backend.config import validate,production_gates
from support_backend.backup import copy_database

class SupportBackendTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'support.sqlite3'
        self.client=TestClient(create_app(self.path))
        self.a=add_fixture_member(self.path,'LAB-A','admin'); self.b=add_fixture_member(self.path,'LAB-B','admin'); self.agent=add_fixture_member(self.path,'LAB-A','agent'); self.agent2=add_fixture_member(self.path,'LAB-A','agent'); self.viewer=add_fixture_member(self.path,'LAB-A','viewer')
    def tearDown(self): self.client.close(); self.tmp.cleanup()
    def h(self,t): return {'Authorization':'Bearer '+t}
    def create(self,t): return self.client.post('/support/tickets',headers=self.h(t),json={'category':'restoration'})
    def listing(self,t): return self.client.get('/support/tickets',headers=self.h(t))
    def update(self,t,id,action='review'): return self.client.post('/support/tickets/'+id+'/update',headers=self.h(t),json={'action':action})
    def test_no_auth(self): self.assertEqual(self.client.get('/support/tickets').status_code,401)
    def test_invalid_auth(self): self.assertEqual(self.listing('x'*43).status_code,401)
    def test_tenant_list(self): self.assertEqual(self.create(self.a).status_code,201); self.assertEqual(self.listing(self.b).json(),[])
    def test_tenant_update(self): self.assertEqual(self.update(self.b,self.create(self.a).json()['id']).status_code,404)
    def test_agent_scope(self): self.create(self.agent); self.assertEqual(self.listing(self.agent2).json(),[]); self.assertEqual(len(self.listing(self.a).json()),1)
    def test_agent_update(self): self.assertEqual(self.update(self.agent2,self.create(self.agent).json()['id']).status_code,404)
    def test_viewer(self): t=self.create(self.agent).json()['id']; self.assertEqual(len(self.listing(self.viewer).json()),1); self.assertEqual(self.create(self.viewer).status_code,403); self.assertEqual(self.update(self.viewer,t).status_code,403)
    def test_admin_resolution(self): t=self.create(self.agent).json()['id']; self.assertEqual(self.update(self.agent,t).status_code,200); self.assertEqual(self.update(self.agent,t,'record_simulated_resolution').status_code,403); r=self.update(self.a,t,'record_simulated_resolution').json(); self.assertEqual(r['history'],['OPEN','IN_REVIEW','SIMULATED_RESOLVED']); self.assertFalse(r['actual_restoration_verified'])
    def test_bad_transition(self): self.assertEqual(self.update(self.a,self.create(self.a).json()['id'],'record_simulated_resolution').status_code,409)
    def test_injected_org(self): r=self.client.post('/support/tickets',headers=self.h(self.a),json={'category':'restoration','org':'LAB-B','secret':'not-for-echo'}); self.assertEqual(r.status_code,422); self.assertNotIn('not-for-echo',r.text)
    def test_no_control_routes(self): self.assertEqual(self.client.post('/api/devices/x/simulate',headers=self.h(self.a)).status_code,404)
    def test_hash(self):
        with connection(self.path) as c: self.assertEqual(c.execute('SELECT count(*) FROM members WHERE token_hash=?',(digest(self.a),)).fetchone()[0],1); self.assertEqual(c.execute('SELECT count(*) FROM members WHERE token_hash=?',(self.a,)).fetchone()[0],0)
    def test_backup_restore(self):
        t=self.create(self.a).json()['id']; backup=copy_database(self.path,self.path.with_name('backup.sqlite3')); restored=copy_database(backup,self.path.with_name('restore.sqlite3'))
        with connection(restored) as c: self.assertEqual(c.execute('SELECT id FROM tickets').fetchone()[0],t); self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok'); self.assertIsNone(c.execute('SELECT id FROM members WHERE token_hash=?',(digest(self.a),)).fetchone())
        self.assertEqual(self.listing(self.a).status_code,200)
    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError): copy_database(self.path,self._existing())
    def _existing(self): p=self.path.with_name('existing.sqlite3'); p.write_text('preserve'); return p
    def test_config(self):
        for env in ({'SUPPORT_MODE':'production'},{'SUPPORT_HOST':'0.0.0.0'},{'SUPPORT_REAL_DEVICE_CONTROL':'true'},{'SUPPORT_DB':'demo.sqlite3'}):
            with self.assertRaises(ValueError): validate(env)
        self.assertEqual(validate({}),Path('support-lab.sqlite3')); self.assertTrue(all(v=='NOT_VERIFIED' for v in production_gates().values()))
