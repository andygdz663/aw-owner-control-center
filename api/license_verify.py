import base64,json,re
from datetime import datetime,timezone
from cryptography.hazmat.primitives.serialization import load_der_public_key
from cryptography.hazmat.primitives.asymmetric import ec,utils
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidSignature
from api.ed25519_license import unique_pairs

def verify_license(envelope,device,now=None,public_key=None):
    now=now or datetime.now(timezone.utc)
    if not isinstance(envelope,str) or len(envelope)>8192: raise ValueError('size')
    try:
        e=json.loads(envelope,object_pairs_hook=unique_pairs)
        if not isinstance(e,dict) or set(e)!={'payload','signature'}: raise ValueError('envelope')
        p=base64.b64decode(e['payload'],validate=True); s=base64.b64decode(e['signature'],validate=True)
        key=public_key or load_der_public_key(base64.b64decode('MIGbMBAGByqGSM49AgEGBSuBBAAjA4GGAAQAIR9UEwIi/MBKyj5OX0cG6Qx31X0o5jkKn1VAqu49S4vTkB/WIVY5XcmuyJz3auR8t6WcmEngjQiD0NSS7RIFz58ACoof1+8Fw8Cv0S3eZCarnZ0u5LuTOsX1PXzvYxmUJSGx+ALaQX5wOt1Ps9XiFfEK7zZPfTa3IzJe4ORXTyftJrE=',validate=True))
        if len(s)!=132: raise ValueError('signature length')
        key.verify(utils.encode_dss_signature(int.from_bytes(s[:66],'big'),int.from_bytes(s[66:],'big')),p,ec.ECDSA(hashes.SHA512()))
        d=json.loads(p,object_pairs_hook=unique_pairs); issued=datetime.fromisoformat(d['issuedUtc']); expires=datetime.fromisoformat(d['expiresUtc'])
        if issued.tzinfo is None or expires.tzinfo is None or (expires-issued).total_seconds() not in (86400,604800,2592000): raise ValueError('duration')
        if d['product']!='AW-COPILOT-ASSIST-V6.5' or not re.fullmatch(r'[A-F0-9]{5}(?:-[A-F0-9]{5}){4}',device) or d['device']!=device or not issued<=now<expires or not re.fullmatch(r'[a-f0-9]{32}',d['licenseId']): raise ValueError('license mismatch')
        return d
    except (InvalidSignature,KeyError,TypeError,ValueError,OverflowError) as e: raise ValueError('Invalid license') from e
