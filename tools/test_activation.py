import tempfile, unittest, json, time, uuid, base64
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from api.ed25519_license import verify_ed25519
from activate_protected_010p import apply, device_code
class Activation(unittest.TestCase):
 def setUp(self):
  self.key=Ed25519PrivateKey.generate();self.dev='a'*64;self.now=int(time.time())-10
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.target=self.root/'active'/'license.json'
  self.verify=lambda raw,device,**kw:verify_ed25519(raw,device,public_key=self.key.public_key(),**kw)
 def tearDown(self):self.tmp.cleanup()
 def make(self,days,device=None):
  p=dict(product='CloserAW.AgentToolkit',license_id=str(uuid.uuid4()),company='Synthetic',device=device or self.dev,issued_at=self.now,expires_at=self.now+days*86400)
  sig=self.key.sign(json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
  f=self.root/(p['license_id']+'.json');f.write_text(json.dumps({'payload':p,'signature':base64.b64encode(sig).decode()}));return f
 def go(self,f):return apply(f,self.target,self.dev,verify=self.verify)
 def test_first(self):self.assertEqual(self.go(self.make(7)),'activated-on-disk')
 def test_renewal_and_backup(self):
  f=self.make(7);self.go(f);g=self.make(30);self.go(g)
  self.assertEqual(self.target.read_bytes(),g.read_bytes())
  self.assertEqual(next(self.target.parent.glob('license-backup-*')).read_bytes(),f.read_bytes())
 def test_downgrade(self):
  f=self.make(30);self.go(f);self.assertEqual(self.go(self.make(7)),'unchanged');self.assertEqual(self.target.read_bytes(),f.read_bytes())
 def test_wrong_device(self):
  with self.assertRaises(ValueError):self.go(self.make(7,'b'*64))
  self.assertFalse(self.target.exists())
 def test_bad_existing(self):
  self.target.parent.mkdir();self.target.write_text('bad')
  with self.assertRaises(ValueError):self.go(self.make(7))
  self.assertEqual(self.target.read_text(),'bad')
 def test_expired_current_renewal(self):
  self.now-=8*86400;f=self.make(7)
  self.target.parent.mkdir();self.target.write_bytes(f.read_bytes())
  self.now=int(time.time())-10;self.assertEqual(self.go(self.make(7)),'activated-on-disk')
 def test_real_device_format(self):self.assertRegex(device_code(),r'^[a-f0-9]{64}$')
if __name__=='__main__':unittest.main()
