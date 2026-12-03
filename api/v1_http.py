"""V1 entry point: isolated database identity, cookie owner auth, device gateway."""
import hashlib
import hmac
import json
import os
import secrets
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
from uuid import UUID
import psycopg
from psycopg.rows import dict_row
from api.ed25519_license import unique_pairs
from api.mfa import decode_secret, matching_step
from api.runtime_guard import SQL, safe_runtime
from api.v1_security import session_token, cookie, csrf, check_write
from api.v1_service import owner, Problem
from api.v1_gateway import gateway

def digest(t): return hashlib.sha256(t.encode()).hexdigest()

def serial(value):
    if isinstance(value,(UUID,datetime)): return value.isoformat() if isinstance(value,datetime) else str(value)
    raise TypeError()

def guard(c, role):
    if os.environ.get('AW_ENVIRONMENT')!='staging' or os.environ.get('AW_ENVIRONMENT_MARKER')!='aw-owner-v1-20261202': return False
    if not safe_runtime(c.execute(SQL).fetchone(),role): return False
    return bool(c.execute('SELECT 1 FROM aw_v1.environment WHERE id=1 AND marker=%s',(os.environ['AW_ENVIRONMENT_MARKER'],)).fetchone())

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass  # Request paths/bodies and credentials are never logged.
    def do_GET(self): self.run(False)
    def do_POST(self): self.run(True)
    def reply(self,status,obj,set_cookie=None):
        raw=json.dumps(obj,default=serial).encode()
        self.send_response(status)
        for k,v in [('Content-Type','application/json'),('Cache-Control','no-store, private'),('X-Content-Type-Options','nosniff'),('X-AW-Environment','staging'),('Content-Length',str(len(raw)))]: self.send_header(k,v)
        if set_cookie: self.send_header('Set-Cookie',set_cookie)
        self.end_headers();self.wfile.write(raw)
    def run(self,post):
        params=parse_qs(urlparse(self.path).query);op=params.get('op',[''])[0]
        device_op=op.removeprefix('v1-device-') if op.startswith('v1-device-') else None
        if device_op is not None and not post: return self.reply(405,{'error':'METHOD_NOT_ALLOWED'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<=n<=16384: return self.reply(413,{'error':'REQUEST_TOO_LARGE'})
            raw=self.rfile.read(n) if post and n else b''
            b=json.loads(raw,object_pairs_hook=unique_pairs) if raw else {}
            if not isinstance(b,dict): raise ValueError()
        except (ValueError,TypeError): return self.reply(400,{'error':'INVALID_JSON'})
        if op=='stripe-webhook':
            if not post:return self.reply(405,{'error':'METHOD_NOT_ALLOWED'})
            from api.v1_stripe import verified_event,accept
            try:
                verified_event(raw,self.headers.get('Stripe-Signature',''))
                with psycopg.connect(os.environ['AW_OWNER_DATABASE_URL'],row_factory=dict_row,connect_timeout=5) as c:
                    if not guard(c,'aw_v1_owner'): raise Problem(503,'DATABASE_IDENTITY_REJECTED')
                    result=accept(c,raw,self.headers.get('Stripe-Signature',''));c.commit()
                    return self.reply(200,result)
            except Problem as e:return self.reply(e.status,{'error':e.code})
            except (psycopg.Error,KeyError):return self.reply(503,{'error':'STAGING_NOT_CONFIGURED'})
        token=session_token(self.headers)
        if device_op is None and post and not check_write(self.headers,token,login=op=='login'):
            return self.reply(403,{'error':'ORIGIN_OR_CSRF_REJECTED'})
        if device_op is None and op!='login' and not token: return self.reply(401,{'error':'OWNER_AUTHENTICATION_REQUIRED'})
        env,role=('AW_OWNER_DATABASE_URL','aw_v1_owner') if device_op is None else (('AW_PAIRING_DATABASE_URL','aw_v1_pairing') if device_op=='enroll' else ('AW_DEVICE_DATABASE_URL','aw_v1_device'))
        if not os.environ.get(env): return self.reply(503,{'error':'STAGING_NOT_CONFIGURED'})
        try:
            with psycopg.connect(os.environ[env],row_factory=dict_row,connect_timeout=5) as c:
                if not guard(c,role): return self.reply(503,{'error':'DATABASE_IDENTITY_REJECTED'})
                try:
                    if device_op is not None:
                        auth=self.headers.get('Authorization','');device_token=auth[7:] if auth.startswith('Bearer ') else ''
                        result=gateway(c,device_op,b,device_token);c.commit();return self.reply(200,result)
                    if op=='login':
                        if not post: raise Problem(405,'METHOD_NOT_ALLOWED')
                        now=time.time();password=os.environ.get('AW_OWNER_PASSWORD','')
                        try: mfa=decode_secret(os.environ.get('AW_OWNER_TOTP_SECRET',''))
                        except ValueError: raise Problem(503,'OWNER_AUTH_NOT_CONFIGURED')
                        if len(password)<24: raise Problem(503,'OWNER_AUTH_NOT_CONFIGURED')
                        r=c.execute('INSERT INTO aw_v1.login_limits VALUES (%s,1,%s) ON CONFLICT(bucket) DO UPDATE SET attempts=CASE WHEN login_limits.expiry<=%s THEN 1 ELSE login_limits.attempts+1 END,expiry=CASE WHEN login_limits.expiry<=%s THEN EXCLUDED.expiry ELSE login_limits.expiry END RETURNING attempts',('owner',now+60,now,now)).fetchone()
                        if r['attempts']>10: raise Problem(429,'RETRY_LATER')
                        supplied=b.get('password');otp=b.get('otp')
                        step=matching_step(mfa,otp if isinstance(otp,str) else '',now)
                        if not isinstance(supplied,str) or len(supplied)>256 or not hmac.compare_digest(supplied.encode(),password.encode()) or step is None: raise Problem(401,'INVALID_AUTHENTICATION')
                        if not c.execute('INSERT INTO aw_v1.owner_mfa_state VALUES(1,%s) ON CONFLICT(id) DO UPDATE SET last_step=excluded.last_step WHERE owner_mfa_state.last_step<excluded.last_step RETURNING id',(step,)).fetchone(): raise Problem(401,'MFA_REPLAY_REJECTED')
                        token=secrets.token_urlsafe(32)
                        c.execute('DELETE FROM aw_v1.sessions WHERE expiry<=%s',(now,))
                        c.execute('INSERT INTO aw_v1.sessions VALUES(%s,%s)',(digest(token),now+1800));c.commit()
                        return self.reply(200,{'ok':True,'csrf':csrf(token),'expires_in':1800},cookie(token))
                    exclusive=op=='logout' and post
                    c.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))' if exclusive else 'SELECT pg_advisory_xact_lock_shared(hashtextextended(%s,0))',(digest(token),))
                    if not c.execute('SELECT 1 FROM aw_v1.sessions WHERE hash=%s AND expiry>%s',(digest(token),time.time())).fetchone(): raise Problem(401,'OWNER_AUTHENTICATION_REQUIRED')
                    if op=='session' and not post:
                        result={'ok':True,'csrf':csrf(token),'environment':'staging'}
                    elif exclusive:
                        c.execute('DELETE FROM aw_v1.sessions WHERE hash=%s',(digest(token),));c.commit();return self.reply(200,{'ok':True},cookie(clear=True))
                    elif op=='devices' and not post:
                        result={'devices':c.execute('SELECT d.id,d.label,d.platform,d.app_version,d.last_seen,d.revoked_at,b.device_code AS bound_device_code FROM public.devices d LEFT JOIN public.device_license_binding b ON b.device_id=d.id ORDER BY d.label').fetchall(),'legacy_read_only':True}
                        for d in result['devices']:
                            d['online']=bool(not d['revoked_at'] and d['last_seen'] and time.time()-d['last_seen']<90)
                            for k in ('last_seen','revoked_at'): d[k]=datetime.fromtimestamp(d[k],__import__('datetime').timezone.utc).isoformat() if d[k] else None
                    elif op.startswith('v1-'): result=owner(c,op[3:],post,b,params)
                    else: raise Problem(409,'LEGACY_WRITE_DISABLED_USE_V1')
                    c.commit();return self.reply(200,result)
                except Problem as e:
                    c.commit()  # Preserve explicit security rejection audit records.
                    return self.reply(e.status,{'error':e.code})
                except psycopg.IntegrityError:
                    c.rollback();return self.reply(409,{'error':'RECORD_CONFLICT'})
        except psycopg.Error:
            return self.reply(503,{'error':'DATABASE_UNAVAILABLE'})
