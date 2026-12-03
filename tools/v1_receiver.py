"""V1 receiver transport. Enrollment/token persistence stays in the DPAPI wrapper.

This module stages artifacts and acknowledges receipt only. Application activation
requires a separately verified product probe; it is never inferred here.
"""
import hashlib
import json
import os
import re
import urllib.request
from urllib.parse import urlsplit
from api.ed25519_license import verify_ed25519
from api.license_inbox import select_and_stage

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): raise ValueError('Redirect refused')

def call(op,payload,token):
    origin=os.environ.get('AW_RECEIVER_APPROVED_ORIGIN','')
    u=urlsplit(origin)
    if u.scheme!='https' or not u.hostname or u.path or u.query or u.fragment or u.username or u.port:
        raise ValueError('Independently approved exact HTTPS origin required')
    if op not in ('enroll','preflight','inbox','receipt','activation'):raise ValueError('Unsupported receiver operation')
    req=urllib.request.Request(origin+'/api?op=v1-device-'+op,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+token},method='POST')
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=15) as r:
        if r.status!=200 or r.headers.get_content_type()!='application/json':raise ValueError('Unexpected gateway response')
        data=r.read(1024*1024+1)
        if len(data)>1024*1024:raise ValueError('Oversized response')
        result=json.loads(data)
        if not isinstance(result,dict):raise ValueError('Invalid response')
        return result

def receive(token,device,inbox,active_envelope,*,request=call,verify=verify_ed25519):
    if not re.fullmatch('[a-f0-9]{64}',device):raise ValueError('Invalid product binding')
    preflight={'active_envelope':active_envelope,'app_version':'AW-V1-Receiver'}
    if active_envelope is None:preflight['active_state']='none'
    if request('preflight',preflight,token).get('ok') is not True:raise ValueError('Preflight refused')
    items=request('inbox',{},token).get('deliveries')
    if not isinstance(items,list):raise ValueError('Invalid inbox')
    valid=[]
    for item in items:
        try:
            raw=item['envelope'];p=verify(raw,device)
            if item['product']!='protected' or hashlib.sha256(raw.encode()).hexdigest()!=item['hash']:continue
            valid.append(item)
        except (ValueError,TypeError,KeyError):continue
    if not valid:return {'state':'NO_VALID_ARTIFACT','activation_confirmed':False}
    chosen=max(valid,key=lambda x:verify(x['envelope'],device)['expires_at'])
    # Stage only; the existing installed license is untouched.
    result=select_and_stage([chosen['envelope']],device,inbox)
    if result not in ('staged','unchanged'):raise ValueError('Artifact not durably staged')
    # Ack the actual staged bytes, not a potentially older downloaded candidate.
    from pathlib import Path
    staged=(Path(inbox)/'latest.json').read_bytes()
    if hashlib.sha256(staged).hexdigest()!=chosen['hash']:
        return {'state':'NEWER_INBOX_PRESERVED','activation_confirmed':False}
    ack={'delivery_id':str(chosen['id']),'nonce':chosen['nonce'],'hash':chosen['hash']}
    if request('receipt',ack,token).get('ok') is not True:raise ValueError('Receipt refused')
    return {'state':'RECEIVED','activation_confirmed':False,'delivery':ack}
