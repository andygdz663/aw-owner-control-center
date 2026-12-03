import base64,json,time,uuid
from pathlib import Path
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from api.v1_security import cookie,session_token,csrf,check_write
from api.ed25519_license import verify_ed25519
from api.v1_products import renewal_allowed
from activate_protected_010p import apply

@pytest.fixture
def signed():
    key=Ed25519PrivateKey.generate();device='a'*64
    def make(days=7,**extra):
        p=dict(product='CloserAW.AgentToolkit',license_id=str(uuid.uuid4()),company='Synthetic',device=device,issued_at=int(time.time())-10)
        p['expires_at']=p['issued_at']+days*86400;p.update(extra)
        sig=key.sign(json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
        return json.dumps({'payload':p,'signature':base64.b64encode(sig).decode()})
    return device,make,lambda raw,dev,**kw:verify_ed25519(raw,dev,public_key=key.public_key(),**kw)

def test_session_cookie():
    token='a'*43;value=cookie(token)
    assert all(x in value for x in ('Secure','HttpOnly','SameSite=Strict','Path=/'))
    assert session_token({'Cookie':value})==token
    assert not session_token({'Authorization':'Bearer '+token})
    assert 'Max-Age=0' in cookie(clear=True)

def test_csrf_and_origin(monkeypatch):
    monkeypatch.setenv('AW_OWNER_ORIGIN','https://owner.example.com');t='a'*43
    h={'Origin':'https://owner.example.com','Content-Type':'application/json','X-CSRF-Token':csrf(t)}
    assert check_write(h,t)
    for key,value in [('Origin','https://evil.example'),('X-CSRF-Token','wrong'),('X-CSRF-Token','é'),('Content-Type','text/plain'),('Sec-Fetch-Site','cross-site')]:
        assert not check_write({**h,key:value},t)
    assert not check_write(h,'')

@pytest.mark.parametrize('extra',[{'product':'wrong'},{'device':'b'*64},{'expires_at':1},{'issued_at':True},{'company':''}])
def test_signed_invalid_fields_rejected(signed,extra):
    device,make,verify=signed
    with pytest.raises(ValueError):verify(make(**extra),device)

def test_unsupported_duration(signed):
    device,make,verify=signed
    with pytest.raises(ValueError):verify(make(2),device)

def test_tampered_signature(signed):
    device,make,verify=signed;p=json.loads(make());p['payload']['company']='Changed'
    with pytest.raises(ValueError):verify(json.dumps(p),device)

def test_duplicate_json_rejected(signed):
    device,make,verify=signed;raw=make().replace('"company": "Synthetic"','"company":"A","company":"Synthetic"')
    with pytest.raises(ValueError):verify(raw,device)

def test_valid_signed_fixture(signed):
    device,make,verify=signed;assert verify(make(),device)['product']=='CloserAW.AgentToolkit'

@pytest.mark.parametrize('failure',['readback','application','replace'])
def test_atomic_rollback(signed,tmp_path,failure):
    device,make,verify=signed;target=tmp_path/'active'/'license.json';old=make(7);new=make(30)
    target.parent.mkdir();target.write_text(old);source=tmp_path/'source.json';source.write_text(new)
    def rejecting(raw,dev,**kw):
        if raw==new and target.exists() and target.read_text()==new: raise ValueError('Synthetic post-replace failure')
        return verify(raw,dev,**kw)
    def bad_replace(a,b): raise OSError('Synthetic replace failure')
    kw={'verify':rejecting if failure=='readback' else verify}
    if failure=='application':kw['confirm']=lambda p:False
    if failure=='replace':kw['replace']=bad_replace
    with pytest.raises((ValueError,OSError)):apply(source,target,device,**kw)
    assert target.read_text()==old
    assert next(target.parent.glob('license-backup-*')).read_text()==old

def test_shorter_and_equal_expiry_rejected(signed,tmp_path):
    device,make,verify=signed;target=tmp_path/'license.json';target.write_text(make(30));old=target.read_bytes();source=tmp_path/'source';source.write_text(make(7))
    assert apply(source,target,device,verify=verify)=='unchanged';assert target.read_bytes()==old
    assert not renewal_allowed(100,100);assert not renewal_allowed(100,99);assert renewal_allowed(100,101)

def test_first_install_failed_confirmation_removes_candidate(signed,tmp_path):
    device,make,verify=signed;target=tmp_path/'license.json';source=tmp_path/'source';source.write_text(make())
    with pytest.raises(ValueError):apply(source,target,device,verify=verify,confirm=lambda p:False)
    assert not target.exists()

def test_browser_has_no_bearer_storage():
    html=Path('public/index.html').read_text(encoding='utf-8')+Path('public/owner.js').read_text(encoding='utf-8')
    assert 'sessionStorage' not in html and 'localStorage' not in html and 'Bearer ' not in html

@pytest.mark.parametrize('product',[[],{},None,1])
def test_malformed_product_returns_validation_error(product):
    from api.v1_service import owner,Problem
    from unittest.mock import Mock
    with pytest.raises(Problem) as e:
        owner(Mock(),'request',True,{'device_id':str(uuid.uuid4()),'idempotency_key':str(uuid.uuid4()),'company':'Synthetic','days':7,'product':product},{})
    assert e.value.status==400
