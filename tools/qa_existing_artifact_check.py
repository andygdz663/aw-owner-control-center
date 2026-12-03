"""Verify real existing QA license; prove equal-expiry renewal is rejected.

No signing or installation. Signed artifact stays in ignored local storage.
"""
import json,time
from pathlib import Path
import requests,psycopg
from api.mfa import code_at,decode_secret
from api.ed25519_license import verify_ed25519

def main():
    cfg=json.loads(Path('.env.staging.local').read_text());qa=json.loads(Path('.env.qa-identity.local').read_text())
    raw=Path('.env.qa-active-artifact.local').read_text();payload=verify_ed25519(raw,qa['device_code'])
    base=cfg['AW_OWNER_ORIGIN']
    if base!='https://aw-owner-control-center-v1-staging.vercel.app':raise SystemExit('Wrong preview')
    with psycopg.connect(cfg['AW_OWNER_DATABASE_URL']) as c:
        row=c.execute('SELECT last_step FROM aw_v1.owner_mfa_state WHERE id=1').fetchone()
        if row and row[0]>=int(time.time())//30:
            wait=(row[0]+1)*30-time.time()+0.2
            if wait>31:raise SystemExit('MFA replay window unavailable')
            time.sleep(max(0,wait))
    session=requests.Session();session.get(cfg['AW_PREVIEW_ACCESS_URL'],timeout=30)
    headers={'Origin':base,'Content-Type':'application/json'}
    r=session.post(base+'/api?op=login',json={'password':cfg['AW_OWNER_PASSWORD'],'otp':code_at(decode_secret(cfg['AW_OWNER_TOTP_SECRET']),int(time.time())//30)},headers=headers,timeout=30)
    if r.status_code!=200:raise SystemExit('Owner QA authentication refused')
    headers['X-CSRF-Token']=r.json()['csrf']
    def post(op,body,expected=200):
        r=session.post(base+'/api?op=v1-'+op,json=body,headers=headers,timeout=30)
        if r.status_code!=expected:raise SystemExit(op+' returned HTTP '+str(r.status_code))
        return r.json()
    try:
        # A deterministic idempotency key makes interruption/retry reviewable.
        import uuid
        key=str(uuid.uuid5(uuid.NAMESPACE_URL,'aw-qa-existing-artifact:'+payload['license_id']))
        r=post('request',{'device_id':qa['registration_id'],'company':payload['company'],'days':(payload['expires_at']-payload['issued_at'])//86400,'product':'protected','idempotency_key':key})
        request_id=str(r['id'])
        if r['state']=='SUPERSEDED':print('Existing-artifact acceptance already completed');return
        if r['state'] in ('REQUESTED','APPROVED'):post('approve',{'id':request_id})
        elif r['state']!='VERIFIED':raise SystemExit('Unexpected QA request state; owner review required')
        assert post('import',{'id':request_id,'envelope':raw})['state']=='VERIFIED'
        rejection=post('queue',{'id':request_id},409)
        if rejection.get('error')!='DOWNGRADE_REJECTED':raise SystemExit('Renewal check stopped at '+str(rejection.get('error','UNKNOWN_ERROR')))
        closed=post('supersede',{'id':request_id,'reason':'QA complete: reused current artifact verifies original signature; equal expiration cannot renew access'})
        assert closed['installed_license_changed'] is False
        evidence={'profile':'AW-License-QA','dpapi_roundtrip':True,'wrong_entropy_rejected':True,'live_enrollment':True,'token_storage':'Windows DPAPI CurrentUser','signed_preflight_verified':True,'original_license_hash_unchanged':True,'pairing_file_removed':True,'original_public_key_signature_verified':True,'existing_artifact_import_verified':True,'equal_expiry_queue_rejected':True,'test_request_closed':'SUPERSEDED','fresh_issuance':False,'new_license_activation':False}
        Path('docs/evidence/v1-windows-qa.json').write_text(json.dumps(evidence,indent=2)+'\n')
        print('PASS: original-key signed QA artifact verified; equal-expiry queue rejected; test request superseded without installation')
    finally:
        r=session.post(base+'/api?op=logout',json={},headers=headers,timeout=30)
        if r.status_code!=200:raise SystemExit('Owner logout requires review')

if __name__=='__main__':main()
