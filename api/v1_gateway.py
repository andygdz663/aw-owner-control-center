"""Device-only authenticated protocol. No owner credentials accepted."""
import hashlib
import json
import re
import secrets
import time
from uuid import uuid4
from api.v1_service import Problem, uid, text
from api.v1_products import verify_artifact

def digest(t): return hashlib.sha256(t.encode()).hexdigest()

def gateway(c, op, b, token):
    q=c.execute
    # Fixed global buckets avoid trusting client-controlled proxy/IP headers.
    cap=20 if op=='enroll' else 600
    if not q('SELECT aw_v1.gateway_limit(%s,%s) AS ok',('enroll' if op=='enroll' else 'device',cap)).fetchone()['ok']:
        raise Problem(429,'RETRY_LATER')
    if op=='enroll':
        profile,code=text(b,'profile_hash',64),text(b,'device_code',64)
        if not re.fullmatch('[a-f0-9]{64}',profile) or not (re.fullmatch('[a-f0-9]{64}',code) or re.fullmatch('[A-F0-9]{5}(?:-[A-F0-9]{5}){4}',code)): raise Problem(400,'INVALID_BINDING')
        i=str(uuid4());t=secrets.token_urlsafe(32)
        ok=q('SELECT aw_v1.enroll(%s,%s,%s,%s,%s) AS ok',(digest(text(b,'code',100)),i,digest(t),profile,code)).fetchone()['ok']
        if not ok: raise Problem(403,'ENROLLMENT_REJECTED')
        return {'id':i,'token':t}
    d=q('SELECT * FROM aw_v1.device_get(%s)',(digest(token),)).fetchone() if token else None
    if not d: raise Problem(401,'DEVICE_AUTHENTICATION_REQUIRED')
    if op=='preflight':
        raw=b.get('active_envelope')
        expiry=None
        if raw is not None:
            try:
                # Expired current access may still establish a signed historical watermark.
                p=json.loads(raw)['payload']
                if d['product']=='copilot':
                    from api.v1_products import artifact_issued_at
                    issued=artifact_issued_at(d['product'],raw)
                else:
                    issued=p['issued_at']
                    if type(issued) is not int: raise ValueError()
                if issued>time.time(): raise ValueError()
                a=verify_artifact(d['product'],raw,d['device_code'],now=issued)
                expiry=a['expires']
            except (ValueError,TypeError,KeyError): raise Problem(400,'INVALID_ACTIVE_ARTIFACT')
        elif b.get('active_state')!='none': raise Problem(400,'ACTIVE_STATE_REQUIRED')
        ok=q('SELECT aw_v1.preflight(%s,%s,%s,%s) AS ok',(digest(token),raw,expiry,text(b,'app_version',100))).fetchone()['ok']
        return {'ok':ok,'activation_confirmed':False}
    if op=='inbox':
        return {'deliveries':q('SELECT * FROM aw_v1.inbox(%s)',(digest(token),)).fetchall()}
    if op in ('receipt','activation'):
        delivery,nonce,artifact_hash=uid(b.get('delivery_id')),text(b,'nonce',100),text(b,'hash',64)
        if not re.fullmatch('[a-f0-9]{64}',artifact_hash): raise Problem(400,'INVALID_HASH')
        outcome='RECEIVED'
        if op=='activation':
            outcome=b.get('outcome')
            if outcome not in ('ACTIVATED','FAILED'): raise Problem(400,'INVALID_OUTCOME')
            if outcome=='ACTIVATED':
                # Receipt and installed bytes alone are insufficient: the trusted receiver
                # must observe the running application's accepted license.
                observation=b.get('application_observation')
                if not isinstance(observation,dict) or observation.get('license_loaded') is not True or observation.get('product')!='CloserAW.AgentToolkit': raise Problem(400,'APPLICATION_CONFIRMATION_REQUIRED')
                try: a=verify_artifact(d['product'],text(b,'active_envelope',8192),d['device_code'])
                except ValueError: raise Problem(400,'INVALID_ACTIVE_ARTIFACT')
                if a['hash']!=artifact_hash or observation.get('license_id')!=a['id']: raise Problem(400,'ACTIVATION_ARTIFACT_MISMATCH')
        ok=q('SELECT aw_v1.receipt(%s,%s,%s,%s,%s) AS ok',(digest(token),delivery,nonce,artifact_hash,outcome)).fetchone()['ok']
        if not ok: raise Problem(409,'ACKNOWLEDGMENT_REJECTED')
        return {'ok':True,'state':outcome,'activation_confirmed':outcome=='ACTIVATED'}
    raise Problem(404,'UNKNOWN_DEVICE_OPERATION')
