"""Isolated prototype: offline signed license validation, no production key."""
import base64, json, re, time, uuid
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
PRODUCT = 'CloserAW.VehicleBridge'

def unique(pairs):
    result = {}
    for k,v in pairs:
        if k in result: raise ValueError('Duplicate field')
        result[k]=v
    return result

def verify(envelope, device, public_key, now=None):
    if not isinstance(envelope,str) or len(envelope.encode('utf-8'))>8192: raise ValueError('Invalid envelope size')
    if not re.fullmatch(r'[a-f0-9]{64}',device): raise ValueError('Invalid device')
    try:
        obj=json.loads(envelope,object_pairs_hook=unique)
        if set(obj)!={'payload','signature'}: raise ValueError('Invalid envelope')
        p=obj['payload']
        if set(p)!={'product','license_id','company','device','issued_at','expires_at'}: raise ValueError('Invalid fields')
        if p['product']!=PRODUCT or p['device']!=device: raise ValueError('Product/device mismatch')
        if str(uuid.UUID(p['license_id']))!=p['license_id']: raise ValueError('Invalid ID')
        if not isinstance(p['company'],str) or not 1<=len(p['company'])<=200: raise ValueError('Invalid company')
        i,e=p['issued_at'],p['expires_at']
        if type(i) is not int or type(e) is not int or e-i not in (86400,604800,2592000): raise ValueError('Invalid duration')
        if not i<=(time.time() if now is None else now)<e: raise ValueError('Expired or not yet valid')
        Ed25519PublicKey.from_public_bytes(public_key).verify(base64.b64decode(obj['signature'],validate=True),json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
        return p
    except (InvalidSignature,TypeError,AttributeError,KeyError,OverflowError) as exc: raise ValueError('Invalid license') from exc
