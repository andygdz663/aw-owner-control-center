"""Synthetic signature-verifier regression tests. Never uses production signing material."""
import base64,json,uuid
from datetime import datetime,timedelta,timezone
from cryptography.hazmat.primitives.asymmetric import ec,utils
from cryptography.hazmat.primitives import hashes
from api.license_verify import verify_license
A="AAAAA-BBBBB-CCCCC-DDDDD-EEEEE"
B="FFFFF-11111-22222-33333-44444"
key=ec.generate_private_key(ec.SECP521R1())
pub=key.public_key()
now=datetime.now(timezone.utc)
def issue(device=A,issued=None,expires=None,signer=None):
 payload=json.dumps({"product":"AW-COPILOT-ASSIST-V6.5","device":device,"licenseId":uuid.uuid4().hex,"issuedUtc":(issued or (now-timedelta(minutes=1))).isoformat(),"expiresUtc":(expires or (now+timedelta(days=2))).isoformat()},separators=(",",":")).encode()
 der=(signer or key).sign(payload,ec.ECDSA(hashes.SHA512()))
 r,s=utils.decode_dss_signature(der)
 sig=r.to_bytes(66,"big")+s.to_bytes(66,"big")
 return json.dumps({"payload":base64.b64encode(payload).decode(),"signature":base64.b64encode(sig).decode()},separators=(",",":"))
def must_reject(name,fn):
 try:fn()
 except ValueError:return name
 raise AssertionError(name+" unexpectedly accepted")
valid=issue()
assert verify_license(valid,A,now=now,public_key=pub)["device"]==A
results=["synthetic_P521_SHA512_signature_valid"]
results.append(must_reject("cross_device_B",lambda:verify_license(valid,B,now=now,public_key=pub)))
results.append(must_reject("production_pinned_key_rejects_test_signature",lambda:verify_license(valid,A,now=now)))
results.append(must_reject("expired",lambda:verify_license(issue(expires=now-timedelta(seconds=1)),A,now=now,public_key=pub)))
results.append(must_reject("future_not_yet_valid",lambda:verify_license(issue(issued=now+timedelta(days=1)),A,now=now,public_key=pub)))
results.append(must_reject("wrong_signing_key",lambda:verify_license(issue(signer=ec.generate_private_key(ec.SECP521R1())),A,now=now,public_key=pub)))
tampered=json.loads(valid)
payload=json.loads(base64.b64decode(tampered["payload"]))
payload["device"]=B
tampered["payload"]=base64.b64encode(json.dumps(payload).encode()).decode()
results.append(must_reject("tampered_payload",lambda:verify_license(json.dumps(tampered),A,now=now,public_key=pub)))
print(json.dumps({"status":"PASS","tests":results,"boundary":"LOCAL_ONLY; NOT AUTHENTICATED HTTP SIGNED LICENSE DELIVERY","production_key_changed":False}))
