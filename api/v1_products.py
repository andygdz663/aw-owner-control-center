"""Product capabilities are evidence, not promises. Never infer scheme from device shape."""
from datetime import datetime, timezone
import hashlib
import base64
import json
from api.ed25519_license import verify_ed25519
from api.license_verify import verify_license

PRODUCTS = {
 'protected': {'name':'Closer AW Protected Edition', 'version':'1.0.2 RC', 'product':'CloserAW.AgentToolkit', 'scheme':'ed25519', 'durations':[7,30], 'status':'staging', 'blocker':None},
 'copilot': {'name':'AW Copilot Assist', 'version':'V6.5', 'product':'AW-COPILOT-ASSIST-V6.5', 'scheme':'ecdsa-p521', 'durations':[], 'supported_durations':[1,7,30], 'status':'blocked', 'blocker':'Windows receiver, atomic installation and application acceptance pending'},
 'vehicle': {'name':'Closer AW Vehicle Bridge Popup', 'version':None, 'product':'CloserAW.VehicleBridge', 'scheme':'ed25519-separate', 'durations':[], 'status':'blocked', 'blocker':'Original pinned trust anchor not provisioned'},
 'crm': {'name':'VICIdial → JimsCRM Auto-Fill', 'version':'0.1.4', 'product':None, 'scheme':None, 'durations':[], 'status':'blocked', 'blocker':'Original 0.1.4 entitlement enforcement not established'},
}

def verify_artifact(product, envelope, device, *, now=None):
    if product == 'protected':
        p = verify_ed25519(envelope, device, now=now)
        return dict(id=p['license_id'], company=p['company'], issued=p['issued_at'], expires=p['expires_at'], days=(p['expires_at']-p['issued_at'])//86400, hash=hashlib.sha256(envelope.encode()).hexdigest())
    if product == 'copilot':
        p = verify_license(envelope, device, now=datetime.fromtimestamp(now, timezone.utc) if now is not None else None)
        if not isinstance(p.get('customer'),str) or not 1<=len(p['customer'].strip())<=200: raise ValueError('customer')
        i, e = (int(datetime.fromisoformat(p[k]).timestamp()) for k in ('issuedUtc','expiresUtc'))
        return dict(id=p['licenseId'], company=p['customer'], issued=i, expires=e, days=(e-i)//86400, hash=hashlib.sha256(envelope.encode()).hexdigest())
    raise ValueError('Product verifier unavailable')

def renewal_allowed(current_expiry, candidate_expiry):
    # Equal expiry cannot extend access and is reserved for identical retries.
    return candidate_expiry > current_expiry


def artifact_issued_at(product, envelope):
    p=json.loads(envelope)['payload']
    if product=='copilot':
        p=json.loads(base64.b64decode(p,validate=True))
        dt=datetime.fromisoformat(p['issuedUtc'])
        if dt.tzinfo is None: raise ValueError('timezone')
        return dt.timestamp()
    if product=='protected' and type(p['issued_at']) is int: return p['issued_at']
    raise ValueError('invalid timestamp')
