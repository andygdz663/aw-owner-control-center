import base64,json,re
from datetime import datetime,timezone
from pathlib import Path
from cryptography.hazmat.primitives.serialization import load_der_public_key
from cryptography.hazmat.primitives.asymmetric import ec,utils
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidSignature

def verify_license(envelope,device,now=None,public_key=None):
    now=now or datetime.now(timezone.utc)
    if not isinstance(envelope,str) or len(envelope)>8192: raise ValueError('size')
    try:
        e=json.loads(envelope); p=base64.b64decode(e['payload'],validate=True); s=base64.b64decode(e['signature'],validate=True)
        key=public_key or load_der_public_key(Path(__file__).with_name('v65-public.der').read_bytes())
        if len(s)!=132: raise ValueError('signature length')
        key.verify(utils.encode_dss_signature(int.from_bytes(s[:66],'big'),int.from_bytes(s[66:],'big')),p,ec.ECDSA(hashes.SHA512()))
        d=json.loads(p); issued=datetime.fromisoformat(d['issuedUtc']); expires=datetime.fromisoformat(d['expiresUtc'])
        if d['product']!='AW-COPILOT-ASSIST-V6.5' or not re.fullmatch(r'[A-F0-9]{5}(?:-[A-F0-9]{5}){4}',device) or d['device']!=device or not issued<=now<expires or not re.fullmatch(r'[a-f0-9]{32}',d['licenseId']): raise ValueError('license mismatch')
        return d
    except (InvalidSignature,KeyError,TypeError,ValueError,OverflowError) as e: raise ValueError('Invalid license') from e
