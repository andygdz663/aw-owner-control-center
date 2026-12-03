"""Copilot's original field/format adapter; all signatures use synthetic keys."""
import base64,json,time,uuid
from datetime import datetime,timezone
import pytest
from cryptography.hazmat.primitives.asymmetric import ec,utils
from cryptography.hazmat.primitives import hashes
from api.license_verify import verify_license
from api import v1_products
@pytest.mark.parametrize('days',[1,7,30])
def test_original_copilot_customer_adapter(monkeypatch,days):
 key=ec.generate_private_key(ec.SECP521R1());now=int(time.time())-10;device='ABCDE-12345-ABCDE-12345-ABCDE'
 def make(**extra):
  payload={'product':'AW-COPILOT-ASSIST-V6.5','customer':'Synthetic Copilot company','device':device,'issuedUtc':datetime.fromtimestamp(now,timezone.utc).isoformat(),'expiresUtc':datetime.fromtimestamp(now+days*86400,timezone.utc).isoformat(),'licenseId':uuid.uuid4().hex}
  payload.update(extra);raw=json.dumps(payload,separators=(',',':')).encode();r,s=utils.decode_dss_signature(key.sign(raw,ec.ECDSA(hashes.SHA512())))
  return json.dumps({'payload':base64.b64encode(raw).decode(),'signature':base64.b64encode(r.to_bytes(66,'big')+s.to_bytes(66,'big')).decode()})
 monkeypatch.setattr(v1_products,'verify_license',lambda envelope,device,**kw:verify_license(envelope,device,public_key=key.public_key(),**kw))
 result=v1_products.verify_artifact('copilot',make(),device)
 assert result['company']=='Synthetic Copilot company' and result['days']==days
 for extra in ({'customer':''},{'product':'CloserAW.AgentToolkit'},{'device':'FFFFF-12345-ABCDE-12345-ABCDE'}):
  with pytest.raises(ValueError):v1_products.verify_artifact('copilot',make(**extra),device)
 assert v1_products.PRODUCTS['copilot']['durations']==[]  # No unverified capability unlocked.
