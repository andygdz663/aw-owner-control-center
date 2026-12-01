"""Verify existing Closer AW ED25519 envelopes; no signing capability."""
import base64
import json
import re
import time
import uuid
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

PRODUCT = "CloserAW.AgentToolkit"
PUBLIC = bytes.fromhex("7a322162867012026ff38da990a66580a35d61edd56523974a5b7fcf12d382fd")
FIELDS = {"product","license_id","company","device","issued_at","expires_at"}

def unique_pairs(pairs):
    result = {}
    for k,v in pairs:
        if k in result:
            raise ValueError("Duplicate JSON key")
        result[k] = v
    return result

def verify_ed25519(envelope, device, *, now=None, public_key=None):
    if not isinstance(envelope,str) or len(envelope.encode("utf-8")) > 8192:
        raise ValueError("Invalid envelope")
    if not isinstance(device,str) or not re.fullmatch(r"[a-f0-9]{64}",device):
        raise ValueError("Invalid device")
    try:
        obj = json.loads(envelope,object_pairs_hook=unique_pairs)
        if not isinstance(obj,dict) or set(obj) != {"payload","signature"}:
            raise ValueError("Invalid envelope")
        p = obj["payload"]
        if not isinstance(p,dict) or set(p) != FIELDS:
            raise ValueError("Invalid payload")
        if p["product"] != PRODUCT or p["device"] != device:
            raise ValueError("Product or device mismatch")
        if not isinstance(p["company"],str) or not 1 <= len(p["company"]) <= 200:
            raise ValueError("Invalid company")
        if str(uuid.UUID(p["license_id"])) != p["license_id"]:
            raise ValueError("Invalid license ID")
        issued, expires = p["issued_at"],p["expires_at"]
        if type(issued) is not int or type(expires) is not int:
            raise ValueError("Invalid timestamps")
        if expires-issued not in (86400,604800,2592000):
            raise ValueError("Unsupported duration")
        if not issued <= (time.time() if now is None else now) < expires:
            raise ValueError("License not currently valid")
        sig = base64.b64decode(obj["signature"],validate=True)
        if len(sig) != 64:
            raise ValueError("Invalid signature size")
        key = public_key if public_key is not None else Ed25519PublicKey.from_public_bytes(PUBLIC)
        key.verify(sig,json.dumps(p,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("utf-8"))
        return p
    except (InvalidSignature,TypeError,AttributeError,KeyError,OverflowError) as exc:
        raise ValueError("Invalid license") from exc
