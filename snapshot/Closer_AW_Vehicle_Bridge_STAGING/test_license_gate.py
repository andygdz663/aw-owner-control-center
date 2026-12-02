import unittest, json, base64, uuid
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from license_gate import verify, PRODUCT
class TestGate(unittest.TestCase):
    def setUp(self):
        self.key=Ed25519PrivateKey.generate(); self.pub=self.key.public_key().public_bytes_raw(); self.device='a'*64
        self.p=dict(product=PRODUCT,license_id=str(uuid.uuid4()),company='Synthetic',device=self.device,issued_at=100,expires_at=86500)
    def envelope(self,**changes):
        p={**self.p,**changes}; sig=self.key.sign(json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()); return json.dumps(dict(payload=p,signature=base64.b64encode(sig).decode()))
    def test_valid(self): self.assertEqual(verify(self.envelope(),self.device,self.pub,101),self.p)
    def test_expired(self):
        with self.assertRaises(ValueError): verify(self.envelope(),self.device,self.pub,86500)
    def test_future(self):
        with self.assertRaises(ValueError): verify(self.envelope(),self.device,self.pub,99)
    def test_wrong_device(self):
        with self.assertRaises(ValueError): verify(self.envelope(),'b'*64,self.pub,101)
    def test_wrong_product(self):
        with self.assertRaises(ValueError): verify(self.envelope(product='CloserAW.AgentToolkit'),self.device,self.pub,101)
    def test_tamper(self):
        obj=json.loads(self.envelope()); obj['payload']['company']='Changed'
        with self.assertRaises(ValueError): verify(json.dumps(obj),self.device,self.pub,101)
    def test_wrong_key(self):
        with self.assertRaises(ValueError): verify(self.envelope(),self.device,Ed25519PrivateKey.generate().public_key().public_bytes_raw(),101)
    def test_duplicate(self):
        with self.assertRaises(ValueError): verify('{"payload":{},"payload":{},"signature":""}',self.device,self.pub,101)
if __name__=='__main__': unittest.main()
