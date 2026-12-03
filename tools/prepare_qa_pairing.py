"""Prepare one owner-approved QA pairing; write its one-time code only locally."""
import json,time
from pathlib import Path
import requests
import psycopg
from api.mfa import decode_secret,code_at

def main():
    cfg=json.loads(Path('.env.staging.local').read_text());qa=json.loads(Path('.env.qa-identity.local').read_text())
    base=cfg['AW_OWNER_ORIGIN']
    if base!='https://aw-owner-control-center-v1-staging.vercel.app' or qa['origin']!='https://aw-owner-v1-device-gateway-staging.vercel.app' or qa['state']!='DPAPI_SELF_TEST_PASSED':raise SystemExit('Unverified QA context')
    # Respect MFA replay protection, rather than changing its stored state.
    with psycopg.connect(cfg['AW_OWNER_DATABASE_URL']) as c:
        row=c.execute('SELECT last_step FROM aw_v1.owner_mfa_state WHERE id=1').fetchone()
        if row and row[0]>=int(time.time())//30:
            delay=(row[0]+1)*30-time.time()+0.2
            if delay>31:raise SystemExit('MFA window not available')
            time.sleep(max(0,delay))
    session=requests.Session();session.get(cfg['AW_PREVIEW_ACCESS_URL'],timeout=30)
    headers={'Origin':base,'Content-Type':'application/json'}
    result=session.post(base+'/api?op=login',json={'password':cfg['AW_OWNER_PASSWORD'],'otp':code_at(decode_secret(cfg['AW_OWNER_TOTP_SECRET']),int(time.time())//30)},headers=headers,timeout=30)
    if result.status_code!=200:raise SystemExit('Owner QA login refused: HTTP '+str(result.status_code))
    headers['X-CSRF-Token']=result.json()['csrf']
    try:
        r=session.post(base+'/api?op=v1-pair',json={'product':'protected','profile_hash':qa['profile_hash'],'device_code':qa['device_code'],'label':'Authorized AW-License-QA V1 acceptance'},headers=headers,timeout=30)
        if r.status_code!=200:raise SystemExit('QA pairing refused: HTTP '+str(r.status_code))
        Path('.env.qa-pair.local').write_text(json.dumps(r.json()))
        print('Prepared ten-minute, exact-profile QA pairing in ignored local file')
    finally:
        logout=session.post(base+'/api?op=logout',json={},headers=headers,timeout=30)
        if logout.status_code!=200:raise SystemExit('Owner logout requires review')

if __name__=='__main__':main()
