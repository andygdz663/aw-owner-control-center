import unittest,json,base64
from datetime import datetime,timedelta,timezone
from api.license_verify import verify_license
from lab_signer_010f import LabSigner

class TestLicense(unittest.TestCase):
    def setUp(self):
        self.s=LabSigner()
        self.device='AAAAA-BBBBB-CCCCC-DDDDD-EEEEE'
        self.now=datetime(2026,11,30,tzinfo=timezone.utc)
    def verify(self,e,device=None,now=None,key=None):
        return verify_license(e,device or self.device,now or self.now,key or self.s.public_key)
    def test_durations(self):
        for days in (1,7,30):
            d=self.verify(self.s.issue(self.device,days,self.now))
            self.assertEqual(datetime.fromisoformat(d['expiresUtc']),self.now+timedelta(days=days))
    def test_wrong_device(self):
        with self.assertRaises(ValueError): self.verify(self.s.issue(self.device,1,self.now),'FFFFF-BBBBB-CCCCC-DDDDD-EEEEE')
    def test_expiry_boundary(self):
        with self.assertRaises(ValueError): self.verify(self.s.issue(self.device,1,self.now),now=self.now+timedelta(days=1))
    def test_future(self):
        with self.assertRaises(ValueError): self.verify(self.s.issue(self.device,1,self.now+timedelta(seconds=1)))
    def test_wrong_key(self):
        with self.assertRaises(ValueError): self.verify(self.s.issue(self.device,1,self.now),key=LabSigner().public_key)
    def test_tamper(self):
        e=json.loads(self.s.issue(self.device,1,self.now))
        p=json.loads(base64.b64decode(e['payload']))
        p['expiresUtc']=(self.now+timedelta(days=999)).isoformat()
        e['payload']=base64.b64encode(json.dumps(p).encode()).decode()
        with self.assertRaises(ValueError): self.verify(json.dumps(e))
    def test_renewal(self):
        a=self.verify(self.s.issue(self.device,1,self.now))
        b=self.verify(self.s.issue(self.device,7,self.now))
        self.assertNotEqual(a['licenseId'],b['licenseId'])
        self.assertGreater(b['expiresUtc'],a['expiresUtc'])
    def test_bad_duration(self):
        with self.assertRaises(ValueError): self.s.issue(self.device,999,self.now)
if __name__=='__main__': unittest.main()
