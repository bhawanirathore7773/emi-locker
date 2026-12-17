import hashlib
import hmac
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from support_backend.webhook_lab import ReceiptLab, WebhookError

class WebhookLabTests(unittest.TestCase):
    def setUp(self):
        self.key = b'x'*32
        self.lab = ReceiptLab(self.key, clock=lambda: 1000)
    def raw(self, **kw):
        return json.dumps(dict(event_id='LAB-EVT-A',reference='LAB-PAY-A',amount_paise=300000,sequence=1,kind='captured',currency='INR') | kw).encode()
    def send(self, raw=None, timestamp='1000', key=None, signature=None):
        raw = self.raw() if raw is None else raw
        if signature is None:
            signature = hmac.new(key or self.key,timestamp.encode()+b'.'+raw,hashlib.sha256).hexdigest()
        return self.lab.accept(raw,timestamp,signature)
    def rejects(self,status,**kw):
        with self.assertRaises(WebhookError) as e: self.send(**kw)
        self.assertEqual(e.exception.status,status)
    def test_capture(self):
        r=self.send(); self.assertEqual(r['status'],'SYNTHETIC_CAPTURE_RECORDED'); self.assertFalse(r['actual_payment_verified']); self.assertFalse(r['actual_restoration_verified'])
    def test_wrong_key(self): self.rejects(401,key=b'y'*32)
    def test_bad_signature(self): self.rejects(401,signature='0'*64)
    def test_expired(self): self.rejects(401,timestamp='699')
    def test_future(self): self.rejects(401,timestamp='1301')
    def test_malformed_timestamp(self): self.rejects(401,timestamp='-1')
    def test_tamper(self):
        sig=hmac.new(self.key,b'1000.'+self.raw(),hashlib.sha256).hexdigest(); self.rejects(401,raw=self.raw(amount_paise=1),signature=sig)
    def test_duplicate(self):
        self.send(); self.assertEqual(self.send()['status'],'DUPLICATE'); self.assertEqual(self.lab.counts()['events'],1)
    def test_conflicting_id(self): self.send(); self.rejects(409,raw=self.raw(amount_paise=2))
    def test_concurrent(self):
        with ThreadPoolExecutor(max_workers=8) as p: rs=list(p.map(lambda _:self.send()['status'],range(16)))
        self.assertEqual(rs.count('SYNTHETIC_CAPTURE_RECORDED'),1); self.assertEqual(self.lab.counts()['events'],1)
    def test_reversal(self):
        self.send(); r=self.send(self.raw(event_id='LAB-EVT-B',sequence=2,kind='reversed')); self.assertEqual(r['status'],'SYNTHETIC_REVERSAL_RECORDED'); self.assertEqual(self.lab.counts()['reversed'],1)
        self.rejects(409,raw=self.raw(event_id='LAB-EVT-C',sequence=3))
    def test_out_of_order(self): self.rejects(409,raw=self.raw(sequence=2,kind='reversed'))
    def test_reversal_amount(self): self.send(); self.rejects(409,raw=self.raw(event_id='LAB-EVT-B',sequence=2,kind='reversed',amount_paise=1))
    def test_bad_fields(self):
        for kw in ({'amount_paise':True},{'amount_paise':1.5},{'currency':'USD'},{'reference':'real-reference'},{'extra':'private'},{'sequence':True}):
            with self.subTest(kw=kw): self.rejects(422,raw=self.raw(**kw))
    def test_duplicate_json_keys(self): self.rejects(422,raw=b'{"event_id":"A","event_id":"B"}')
    def test_oversize(self): self.rejects(413,raw=b'x'*4097)
    def test_capacity(self):
        self.lab=ReceiptLab(self.key,clock=lambda:1000,capacity=1); self.send(); self.rejects(503,raw=self.raw(event_id='LAB-EVT-B',reference='LAB-PAY-B')); self.assertEqual(self.send()['status'],'DUPLICATE')
    def test_no_weak_key(self):
        with self.assertRaises(ValueError): ReceiptLab(b'weak')
