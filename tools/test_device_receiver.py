import json, tempfile, unittest, time, uuid, base64
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import device_receiver as r
from api.ed25519_license import verify_ed25519
from api import license_inbox

class ReceiverTests(unittest.TestCase):
 def setUp(self):
  self.key=Ed25519PrivateKey.generate()
  self.device='a'*64
  self.now=int(time.time())-10
  self.tmp=tempfile.TemporaryDirectory()
  self.inbox=Path(self.tmp.name)
  self.ver=lambda raw,dev,public_key=None,**kw: verify_ed25519(raw,dev,public_key=self.key.public_key(),**kw)
  self.p1=patch.object(r,'verify_ed25519',self.ver);self.p1.start()
  self.p2=patch.object(license_inbox,'verify_ed25519',self.ver);self.p2.start()
 def tearDown(self):
  self.p2.stop();self.p1.stop();self.tmp.cleanup()
 def item(self,days=7,device=None):
  p=dict(product='CloserAW.AgentToolkit',license_id=str(uuid.uuid4()),company='Synthetic',device=device or self.device,issued_at=self.now,expires_at=self.now+86400*days)
  sig=self.key.sign(json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
  raw=json.dumps(dict(payload=p,signature=base64.b64encode(sig).decode()))
  return dict(id=p['license_id'],scheme='ed25519',device_code=p['device'],envelope=raw)
 def run_items(self,items):
  return r.receive('https://gateway.example.org','synthetic',self.device,self.inbox,request=lambda b,o,p,t: {'ok':True} if o=='heartbeat' else {'licenses':items})
 def test_origin(self):
  self.assertEqual(r.origin('https://gateway.example.org/'),'https://gateway.example.org')
  for v in ['http://gateway.example.org','https://foo.vercel.app','https://gateway.example.org/a','https://user@gateway.example.org','https://gateway.example.org?x=1','https://gateway.example.org:444']:
   with self.assertRaises(ValueError):r.origin(v)
 def test_valid(self):self.assertEqual(self.run_items([self.item()]),'staged')
 def test_downgrade(self):
  self.run_items([self.item(30)])
  self.assertEqual(self.run_items([self.item(7)]),'unchanged')
 def test_wrong_device(self):self.assertEqual(self.run_items([self.item(device='b'*64)]),'no-valid-license')
 def test_tamper(self):
  x=self.item();p=json.loads(x['envelope']);p['payload']['company']='changed';x['envelope']=json.dumps(p)
  self.assertEqual(self.run_items([x]),'no-valid-license')
 def test_id_mismatch(self):
  x=self.item();x['id']=str(uuid.uuid4())
  self.assertEqual(self.run_items([x]),'no-valid-license')
 def test_heartbeat_failure(self):
  with self.assertRaises(ValueError):r.receive('https://gateway.example.org','test',self.device,self.inbox,request=lambda *a:{'ok':False})
 def test_expired(self):
  self.now-=86400*8
  self.assertEqual(self.run_items([self.item()]),'no-valid-license')
 def test_best(self):
  a,b=self.item(7),self.item(30)
  self.run_items([a,b]);self.assertEqual(json.loads((self.inbox/'latest.json').read_text())['payload']['license_id'],b['id'])
 def test_no_overwrite_on_invalid(self):
  self.run_items([self.item()]);old=(self.inbox/'latest.json').read_bytes()
  self.run_items([{'scheme':'ed25519','device_code':self.device,'envelope':'invalid'}])
  self.assertEqual((self.inbox/'latest.json').read_bytes(),old)
if __name__=='__main__':unittest.main()
