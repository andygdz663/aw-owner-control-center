"""Unauthenticated deployment/asset identity verification; never resets or bypasses owner auth."""
import hashlib,json
from pathlib import Path
import requests
root=Path(__file__).resolve().parents[1];base='https://aw-owner-control-center-v1-staging.vercel.app'
results={};session=requests.Session()
cfg=json.loads((root/'.env.staging.local').read_text())
session.get(cfg['AW_PREVIEW_ACCESS_URL'],timeout=30)
for asset in ('index.html','owner.js','owner-utils.js','owner.css','icon.svg','app.webmanifest','sw.js'):
 r=session.get(base+'/'+asset,timeout=30);assert r.status_code==200 and r.url.startswith(base+'/'),(asset,r.status_code)
 expected=(root/'public'/asset).read_bytes().replace(b'\r\n',b'\n')
 actual=r.content.replace(b'\r\n',b'\n')
 assert actual==expected,asset
 results[asset]={'http':r.status_code,'source_sha256':hashlib.sha256(actual).hexdigest()}
for op in ('session','v1-overview','v1-devices','v1-customers','v1-requests'):
 r=session.get(base+'/api?op='+op,timeout=30);assert r.status_code==401
 assert 'no-store' in r.headers.get('Cache-Control','')
 results[op]={'http':401,'cache':'no-store'}
record={'runtime_commit':'f6cd7a08c9350a1ab6650e096307c89d88b529f9','deployment_id':'dpl_8bHQBHjp4LyopKBgiNJCshDxAQJS','target':'staging','origin':base,'checks':results,'authenticated_browser_acceptance':'BLOCKED pending owner current sign-in'}
(root/'docs/evidence/v1-dashboard-deployment.json').write_text(json.dumps(record,indent=2)+'\n')
print('PASS: seven deployed asset hashes match reviewed source; five protected API reads reject unauthenticated access')
