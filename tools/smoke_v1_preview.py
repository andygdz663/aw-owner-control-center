"""Owner-authenticated smoke test on the exact new alias. Never prints credentials."""
import json,time,uuid
from pathlib import Path
import requests
from api.mfa import code_at,decode_secret

cfg=json.loads(Path('.env.staging.local').read_text());base=cfg['AW_OWNER_ORIGIN']
if base!='https://aw-owner-control-center-v1-staging.vercel.app':raise SystemExit('Unexpected preview origin')
s=requests.Session();s.get(cfg['AW_PREVIEW_ACCESS_URL'],timeout=30)
results={}
def check(name,response,expected):
    results[name]={'status':response.status_code,'expected':expected}
    if response.status_code!=expected:
        try:reason=response.json().get('error','UNEXPECTED_RESPONSE')
        except ValueError:reason='NON_JSON_'+response.headers.get('Content-Type','unknown')
        raise SystemExit(name+': unexpected HTTP '+str(response.status_code)+' '+str(reason))
    return response
check('page',s.get(base+'/',timeout=30),200)
check('unauthenticated_owner',s.get(base+'/api?op=v1-overview',timeout=30),401)
h={'Origin':base,'Content-Type':'application/json'}
check('invalid_password',s.post(base+'/api?op=login',json={'password':'invalid','otp':'123456'},headers=h,timeout=30),401)
check('wrong_origin',s.post(base+'/api?op=login',json={},headers={**h,'Origin':'https://invalid.example'},timeout=30),403)
otp=code_at(decode_secret(cfg['AW_OWNER_TOTP_SECRET']),int(time.time())//30)
r=check('owner_login',s.post(base+'/api?op=login',json={'password':cfg['AW_OWNER_PASSWORD'],'otp':otp},headers=h,timeout=30),200)
assert all(x in r.headers['Set-Cookie'] for x in ('Secure','HttpOnly','SameSite=Strict'))
assert 'token' not in r.json();h['X-CSRF-Token']=r.json()['csrf']
overview=check('authenticated_overview',s.get(base+'/api?op=v1-overview',timeout=30),200)
assert overview.json()['environment']=='staging';assert 'no-store' in overview.headers['Cache-Control']
for op in ('v1-products','v1-devices','v1-requests','v1-customers','v1-notifications','v1-audit','v1-settings','v1-payments','v1-releases','devices'):
    check(op,s.get(base+'/api?op='+op,timeout=30),200)
check('csrf_rejected',s.post(base+'/api?op=v1-customer-save',json={'company':'Synthetic preview'},headers={'Origin':base},timeout=30),403)
check('non_ascii_csrf_rejected',s.post(base+'/api?op=v1-customer-save',json={'company':'Synthetic preview'},headers={**h,'X-CSRF-Token':'é'},timeout=30),403)
check('malformed_product_rejected',s.post(base+'/api?op=v1-request',json={'device_id':str(uuid.uuid4()),'idempotency_key':str(uuid.uuid4()),'company':'Synthetic','days':7,'product':[]},headers=h,timeout=30),400)
check('invalid_device_token',s.post(base+'/api?op=v1-device-inbox',json={},headers={'Authorization':'Bearer synthetic-invalid'},timeout=30),401)
check('stripe_unconnected',s.post(base+'/api?op=stripe-webhook',json={},timeout=30),503)
gateway='https://aw-owner-v1-device-gateway-staging.vercel.app'
check('gateway_owner_route_blocked',requests.post(gateway+'/api?op=login',json={},timeout=30),404)
profile,device=uuid.uuid4().hex*2,uuid.uuid4().hex*2
pair=check('pair_exact_profile',s.post(base+'/api?op=v1-pair',json={'product':'protected','profile_hash':profile,'device_code':device,'label':'Synthetic deployed gateway QA'},headers=h,timeout=30),200).json()
enroll={'code':pair['pairing_code'],'profile_hash':profile,'device_code':device}
registered=check('gateway_enroll',requests.post(gateway+'/api?op=v1-device-enroll',json=enroll,timeout=30),200).json()
dh={'Authorization':'Bearer '+registered['token']}
check('pair_replay_rejected',requests.post(gateway+'/api?op=v1-device-enroll',json=enroll,timeout=30),403)
check('gateway_preflight',requests.post(gateway+'/api?op=v1-device-preflight',json={'active_envelope':None,'active_state':'none','app_version':'Synthetic HTTP acceptance'},headers=dh,timeout=30),200)
check('gateway_inbox',requests.post(gateway+'/api?op=v1-device-inbox',json={},headers=dh,timeout=30),200)
check('revoke_synthetic_registration',s.post(base+'/api?op=v1-registration-status',json={'id':registered['id'],'status':'revoked'},headers=h,timeout=30),200)
check('gateway_revocation_enforced',requests.post(gateway+'/api?op=v1-device-inbox',json={},headers=dh,timeout=30),401)
check('logout',s.post(base+'/api?op=logout',json={},headers=h,timeout=30),200)
check('session_after_logout',s.get(base+'/api?op=v1-overview',timeout=30),401)
Path('docs/evidence').mkdir(exist_ok=True)
Path('docs/evidence/v1-preview-smoke.json').write_text(json.dumps({'origin':base,'checks':results},indent=2)+'\n')
print('PASS: '+str(len(results))+' protected-preview HTTP checks; evidence contains status codes only')
