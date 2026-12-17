import tempfile, unittest
from pathlib import Path
from fastapi.testclient import TestClient
import app

class DemoTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); app.DB=Path(self.temp.name)/'test.db'; app.init(); self.client=TestClient(app.app); self.auth=('admin',app.ADMIN_PASSWORD)
    def tearDown(self): self.temp.cleanup()
    def test_lifecycle(self):
        self.assertEqual(self.client.get('/api/devices').status_code,401)
        token=self.client.post('/api/tokens',auth=self.auth).json()['url'].split('#')[1]
        data={'token':token,'label':'Test device','consent':False}
        self.assertEqual(self.client.post('/api/enroll',json=data).status_code,400)
        data['consent']=True
        r=self.client.post('/api/enroll',json=data); self.assertEqual(r.status_code,200); d=r.json()['id']
        self.assertEqual(self.client.post('/api/enroll',json=data).status_code,400)
        url=f'/api/devices/{d}/simulate'
        self.assertEqual(self.client.post(url,json={'action':'lock'}).status_code,401)
        for action,state in [('lock','SIMULATED_LOCKED'),('unlock','ACTIVE'),('release','RELEASED')]:
            self.assertEqual(self.client.post(url,auth=self.auth,json={'action':action}).json()['state'],state)
        self.assertEqual(self.client.post(url,auth=self.auth,json={'action':'lock'}).status_code,409)
        self.assertEqual(len(self.client.get('/api/events',auth=self.auth).json()),4)
if __name__=='__main__': unittest.main()
