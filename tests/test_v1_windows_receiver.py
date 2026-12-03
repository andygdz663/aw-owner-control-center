import json,os,uuid
import pytest
from v1_windows_receiver import enroll,load,context,ORIGIN,dpapi,profile_hash

def test_enrollment_is_exclusive_and_ciphertext_only(tmp_path):
    path=tmp_path/'enrollment.json';token='a'*43;profile='b'*64;device='c'*64
    def protect(value,entropy):assert entropy==context(profile,device);return b'encrypted-fixture'
    result=enroll(path,profile,device,'one-time',request=lambda *a:{'id':str(uuid.uuid4()),'token':token},protect=protect)
    assert result['state']=='ENROLLED' and token not in path.read_text()
    assert load(path,profile,device,unprotect=lambda *a:token.encode())==token
    with pytest.raises(FileExistsError):enroll(path,profile,device,'other',request=lambda *a:pytest.fail('Duplicate attempted network enrollment'),protect=protect)

@pytest.mark.parametrize('field,value',[('origin','https://wrong.example'),('profile_hash','d'*64),('device_code','e'*64),('version',2)])
def test_state_mismatch_rejected_before_decrypt(tmp_path,field,value):
    p=tmp_path/'state';state={'origin':ORIGIN,'profile_hash':'b'*64,'device_code':'c'*64,'version':1};state[field]=value;p.write_text(json.dumps(state))
    with pytest.raises(ValueError):load(p,'b'*64,'c'*64,unprotect=lambda *a:pytest.fail('Mismatched state decrypted'))

@pytest.mark.skipif(os.name!='nt',reason='Actual Windows DPAPI required')
def test_actual_dpapi_and_windows_token_identity():
    value=b'synthetic-test-token';entropy=context(profile_hash(),'c'*64)
    ciphertext=dpapi(value,entropy)
    assert ciphertext!=value and dpapi(ciphertext,entropy,decrypt=True)==value
    with pytest.raises(ValueError):dpapi(ciphertext,b'wrong-context',decrypt=True)
