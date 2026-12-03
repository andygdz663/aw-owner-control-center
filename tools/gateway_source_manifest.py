"""Explicit source-only deployment manifest. Never includes local configuration."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
paths=['api/ed25519_license.py','api/license_verify.py','api/mfa.py','api/runtime_guard.py','api/v1_security.py','api/v1_products.py','api/v1_service.py','api/v1_gateway.py','api/v1_http.py','api/v1_limits.py','api/v1_expiration.py','requirements.txt']
def files():
    result=[{'file':p,'data':(root/p).read_text(encoding='utf-8')} for p in paths]
    result.append({'file':'api/index.py','data':(root/'api/device_entry.py').read_text(encoding='utf-8')})
    result.append({'file':'public/index.html','data':'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AW Device Gateway</title><h1>AW Device Gateway — STAGING</h1><p>Authorized receiver operations only. No owner sign-in, signing keys or billing operations.</p></html>'})
    result.append({'file':'vercel.json','data':json.dumps({'rewrites':[{'source':'/api','destination':'/api/index'}],'headers':[{'source':'/(.*)','headers':[{'key':'Cache-Control','value':'no-store'},{'key':'X-Content-Type-Options','value':'nosniff'},{'key':'Content-Security-Policy','value':"default-src 'none'; frame-ancestors 'none'"}]}]})})
    return result
if __name__=='__main__':print(json.dumps(files()))
