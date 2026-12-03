import hashlib,json,time,uuid,base64
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from api.ed25519_license import verify_ed25519
from api import license_inbox
from v1_receiver import receive

def test_receipt_follows_durable_staging_and_never_implies_activation(tmp_path,monkeypatch):
    key=Ed25519PrivateKey.generate();dev='a'*64;now=int(time.time())-10
    p=dict(product='CloserAW.AgentToolkit',license_id=str(uuid.uuid4()),company='Synthetic',device=dev,issued_at=now,expires_at=now+7*86400)
    raw=json.dumps({'payload':p,'signature':base64.b64encode(key.sign(json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())).decode()})
    verify=lambda raw,dev,public_key=None,**kw:verify_ed25519(raw,dev,public_key=key.public_key(),**kw)
    monkeypatch.setattr(license_inbox,'verify_ed25519',verify)
    item={'id':str(uuid.uuid4()),'nonce':'synthetic-nonce','hash':hashlib.sha256(raw.encode()).hexdigest(),'envelope':raw,'product':'protected'}
    calls=[]
    def request(op,b,token):
        calls.append(op)
        if op=='preflight':return {'ok':True}
        if op=='inbox':return {'deliveries':[item]}
        assert op=='receipt'
        assert (tmp_path/'latest.json').read_text()==raw
        assert b['hash']==item['hash'];return {'ok':True}
    result=receive('synthetic',dev,tmp_path,None,request=request,verify=verify)
    assert result['state']=='RECEIVED' and result['activation_confirmed'] is False
    assert calls==['preflight','inbox','receipt']
    assert receive('synthetic',dev,tmp_path,None,request=request,verify=verify)['state']=='RECEIVED'

def test_offline_preflight_does_not_touch_active_or_inbox(tmp_path):
    active=tmp_path/'active';active.write_text('preserved')
    def offline(*args):raise OSError('Synthetic offline')
    with pytest.raises(OSError):receive('synthetic','a'*64,tmp_path/'inbox',None,request=offline)
    assert active.read_text()=='preserved' and not (tmp_path/'inbox').exists()
