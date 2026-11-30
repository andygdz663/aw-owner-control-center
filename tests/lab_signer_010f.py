"""Synthetic-only V6.5 fixture generator. Never loads or exports a private key."""
import base64,json,re
from datetime import datetime,timedelta,timezone
from uuid import uuid4
from cryptography.hazmat.primitives.asymmetric import ec,utils
from cryptography.hazmat.primitives import hashes

class LabSigner:
    def __init__(self):
        self._key=ec.generate_private_key(ec.SECP521R1())
    @property
    def public_key(self):
        return self._key.public_key()
    def issue(self,device,days,now=None):
        if not re.fullmatch(r'[A-F0-9]{5}(?:-[A-F0-9]{5}){4}',device):
            raise ValueError('Invalid device')
        if type(days) is not int or days not in (1,7,30):
            raise ValueError('Invalid duration')
        now=now or datetime.now(timezone.utc)
        if now.tzinfo is None: raise ValueError('Timezone required')
        payload={'product':'AW-COPILOT-ASSIST-V6.5','device':device,'issuedUtc':now.isoformat(),'expiresUtc':(now+timedelta(days=days)).isoformat(),'licenseId':uuid4().hex}
        p=json.dumps(payload,separators=(',',':')).encode()
        r,s=utils.decode_dss_signature(self._key.sign(p,ec.ECDSA(hashes.SHA512())))
        return json.dumps({'payload':base64.b64encode(p).decode(),'signature':base64.b64encode(r.to_bytes(66,'big')+s.to_bytes(66,'big')).decode()})
