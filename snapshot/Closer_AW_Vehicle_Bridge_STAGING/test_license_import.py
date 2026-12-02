import base64
import json
import tempfile
import unittest
import uuid
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from license_gate import PRODUCT
from license_import import import_signed_license

class ImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.src = self.folder/'incoming.json'
        self.dst = self.folder/'installed'/'license.json'
        self.key = Ed25519PrivateKey.generate()
        self.pub = self.key.public_key().public_bytes_raw()
        self.device = 'a'*64
        self.p = dict(product=PRODUCT,license_id=str(uuid.uuid4()),company='Synthetic',device=self.device,issued_at=100,expires_at=86500)
    def write(self, **changes):
        p = {**self.p, **changes}
        msg = json.dumps(p, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()
        self.src.write_text(json.dumps({'payload':p,'signature':base64.b64encode(self.key.sign(msg)).decode()}),encoding='utf-8')
    def test_import_and_replace(self):
        self.write()
        self.assertEqual(import_signed_license(self.src,self.dst,device=self.device,trusted_public_key=self.pub,now=101),self.dst)
        self.assertEqual(self.src.read_bytes(),self.dst.read_bytes())
    def test_expired_preserves_existing(self):
        self.dst.parent.mkdir(); self.dst.write_text('old')
        self.write()
        with self.assertRaises(ValueError): import_signed_license(self.src,self.dst,device=self.device,trusted_public_key=self.pub,now=86500)
        self.assertEqual(self.dst.read_text(),'old')
    def test_wrong_device_preserves_existing(self):
        self.dst.parent.mkdir(); self.dst.write_text('old')
        self.write()
        with self.assertRaises(ValueError): import_signed_license(self.src,self.dst,device='b'*64,trusted_public_key=self.pub,now=101)
        self.assertEqual(self.dst.read_text(),'old')
    def test_missing_key_rejected(self):
        self.write()
        with self.assertRaises(ValueError): import_signed_license(self.src,self.dst,device=self.device,trusted_public_key=None,now=101)
        self.assertFalse(self.dst.exists())
    def test_tampered_preserves_existing(self):
        self.dst.parent.mkdir(); self.dst.write_text('old')
        self.write()
        obj=json.loads(self.src.read_text()); obj['payload']['company']='Tampered'; self.src.write_text(json.dumps(obj))
        with self.assertRaises(ValueError): import_signed_license(self.src,self.dst,device=self.device,trusted_public_key=self.pub,now=101)
        self.assertEqual(self.dst.read_text(),'old')
    def test_same_path_rejected(self):
        self.write()
        with self.assertRaises(ValueError): import_signed_license(self.src,self.src,device=self.device,trusted_public_key=self.pub,now=101)
