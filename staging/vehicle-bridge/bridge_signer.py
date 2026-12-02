"""Owner-side offline Vehicle Bridge license issuer. Never bundle a private key."""
import base64, json, time, uuid, re
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
PRODUCT = 'CloserAW.VehicleBridge'
def issue(private_pem, company, device, days, *, now=None):
    if type(days) is not int or days not in (1,7,30): raise ValueError('Invalid duration')
    if not isinstance(company,str) or not 1<=len(company)<=200: raise ValueError('Invalid company')
    if not isinstance(device,str) or re.fullmatch('[a-f0-9]{64}',device) is None: raise ValueError('Invalid device')
    ts=int(time.time() if now is None else now)
    p=dict(product=PRODUCT,license_id=str(uuid.uuid4()),company=company,device=device,issued_at=ts,expires_at=ts+days*86400)
    key=serialization.load_pem_private_key(private_pem,password=None)
    if not isinstance(key,Ed25519PrivateKey): raise ValueError('Wrong key algorithm')
    msg=json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
    return json.dumps(dict(payload=p,signature=base64.b64encode(key.sign(msg)).decode()),separators=(',',':'))
