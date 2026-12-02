from http.server import BaseHTTPRequestHandler
import os,json,time,secrets,hashlib,hmac,uuid,re
from urllib.parse import urlparse,parse_qs
import psycopg
from psycopg.rows import dict_row
from api.license_verify import verify_license
from api.ed25519_license import verify_ed25519

def verify_delivery(envelope, code):
 if re.fullmatch(r'[a-f0-9]{64}',code):
  p=verify_ed25519(envelope,code)
  return p['license_id'], 'ed25519'
 return verify_license(envelope,code)['licenseId'], 'v65'

from api.lifecycle_draft import change, list_licenses
from api.mfa import decode_secret, matching_step
from api.runtime_guard import SQL, safe_runtime

def digest(s): return hashlib.sha256(s.encode()).hexdigest()
class handler(BaseHTTPRequestHandler):
 def do_GET(self): self.handle_api(False)
 def do_POST(self): self.handle_api(True)
 def reply(self,status,obj):
  b=json.dumps(obj).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
 def handle_api(self,post):
  try:
   n=int(self.headers.get('Content-Length','0'))
   if not 0<=n<=8192: return self.reply(413,{'error':'Invalid size'})
   data=json.loads(self.rfile.read(n)) if post and n else {}
   if not isinstance(data,dict): raise ValueError()
  except (ValueError,TypeError): return self.reply(400,{'error':'Invalid request'})
  op=parse_qs(urlparse(self.path).query).get('op',[''])[0]; now=time.time(); auth=self.headers.get('Authorization',''); token=auth[7:] if auth.startswith('Bearer ') else ''
  def field(k,m):
   v=data.get(k,''); return v.strip() if isinstance(v,str) and len(v)<=m else ''
  # Device and pairing requests use separate, least-privileged gateway roles.
  gateway = {'heartbeat': ('AW_DEVICE_DATABASE_URL', 'aw_device_api'),
             'fetch-license': ('AW_DEVICE_DATABASE_URL', 'aw_device_api'),
             'enroll': ('AW_PAIRING_DATABASE_URL', 'aw_pairing_api')}
  if op in gateway:
   if not post: return self.reply(405, {'error':'Method not allowed'})
   env_name,expected_role=gateway[op]
   if not os.environ.get(env_name): return self.reply(503,{'error':'Not configured'})
   try:
    with psycopg.connect(os.environ[env_name],row_factory=dict_row,connect_timeout=5) as c:
     if not safe_runtime(c.execute(SQL).fetchone(),expected_role): return self.reply(503,{'error':'Database identity rejected'})
     if op=='heartbeat':
      ok=c.execute('SELECT aw_device_gateway.heartbeat(%s,%s) AS ok',(digest(token),field('app_version',100))).fetchone()['ok'] if token else False
      return self.reply(200 if ok else 401, {'ok':True} if ok else {'error':'Device authentication failed'})
     if op=='fetch-license':
      rows=c.execute('SELECT authenticated,id,device_code,envelope FROM aw_device_gateway.fetch_licenses(%s)',(digest(token),)).fetchall() if token else []
      if not rows: return self.reply(401,{'error':'Device authentication failed'})
      valid=[]
      for row in rows:
       if row['id'] is None: continue
       try:
        _, scheme=verify_delivery(row['envelope'],row['device_code'])
        valid.append({'id':row['id'],'device_code':row['device_code'],'envelope':row['envelope'],'scheme':scheme})
       except ValueError: pass
      return self.reply(200,{'licenses':valid})
     label=field('label',100);code=field('code',100)
     if not label or not code: return self.reply(400,{'error':'Missing label or code'})
     t=secrets.token_urlsafe(32); i=str(uuid.uuid4())
     ok=c.execute('SELECT aw_pairing_gateway.enroll(%s,%s,%s,%s,%s) AS ok',(digest(code),i,label,digest(t),field('platform',100))).fetchone()['ok']
     return self.reply(200 if ok else 403, {'token':t,'id':i} if ok else {'error':'Invalid or expired pairing code'})
   except psycopg.Error: return self.reply(503,{'error':'Database unavailable'})
  password=os.environ.get('AW_OWNER_PASSWORD','')
  try: mfa_key=decode_secret(os.environ.get('AW_OWNER_TOTP_SECRET',''))
  except ValueError: return self.reply(503,{'error':'Not configured'})
  if len(password)<24 or not os.environ.get('AW_OWNER_DATABASE_URL'): return self.reply(503,{'error':'Not configured'})
  try:
   with psycopg.connect(os.environ['AW_OWNER_DATABASE_URL'],row_factory=dict_row,connect_timeout=5) as c:
    if not safe_runtime(c.execute(SQL).fetchone(),'aw_owner_api'): return self.reply(503,{'error':'Database identity rejected'})
    def q(sql,args=()): return c.execute(sql,args)
    def done(status,obj): c.commit(); return self.reply(status,obj)
    if op=='login' and post:
     # Global limit deliberately avoids trusting spoofable client IP headers.
     r=q('INSERT INTO login_limits VALUES (%s,1,%s) ON CONFLICT(bucket) DO UPDATE SET attempts=CASE WHEN login_limits.expiry<=%s THEN 1 ELSE login_limits.attempts+1 END,expiry=CASE WHEN login_limits.expiry<=%s THEN EXCLUDED.expiry ELSE login_limits.expiry END RETURNING attempts',('owner',now+60,now,now)).fetchone()
     if r['attempts']>10: return done(429,{'error':'Retry later'})
     step=matching_step(mfa_key,field('otp',6),now)
     if not hmac.compare_digest(field('password',256).encode(),password.encode()) or step is None: return done(401,{'error':'Invalid authentication'})
     if not q('INSERT INTO owner_mfa_state (id,last_step) VALUES (1,%s) ON CONFLICT(id) DO UPDATE SET last_step=EXCLUDED.last_step WHERE owner_mfa_state.last_step<EXCLUDED.last_step RETURNING id',(step,)).fetchone(): return done(401,{'error':'Invalid authentication'})
     t=secrets.token_urlsafe(32); q('DELETE FROM sessions WHERE expiry<=%s',(now,)); q('INSERT INTO sessions VALUES (%s,%s)',(digest(t),now+1800)); return done(200,{'token':t})
    # Lock per owner-session token until transaction commit. Advisory locks do
    # not require UPDATE permission on sessions; aw_owner_api remains restricted.
    # A shared lock allows concurrent owner operations. Logout takes an
    # exclusive lock, waiting for earlier shared-lock transactions to commit.
    if not token: return done(401,{'error':'Owner authentication required'})
    session_hash=digest(token)
    q('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))' if op=='logout' and post else 'SELECT pg_advisory_xact_lock_shared(hashtextextended(%s,0))',(session_hash,))
    if op=='logout' and post:
     if not q('DELETE FROM sessions WHERE hash=%s AND expiry>%s RETURNING hash',(session_hash,now)).fetchone(): return done(401,{'error':'Owner authentication required'})
     return done(200,{'ok':True})
    if not q('SELECT 1 FROM sessions WHERE hash=%s AND expiry>%s',(session_hash,now)).fetchone(): return done(401,{'error':'Owner authentication required'})
    if op=='lifecycle-list' and not post:
     rows=list_licenses(c)
     return done(200,{'licenses':[{**r,'id':str(r['id']),'expires_at':r['expires_at'].isoformat()} for r in rows]})
    if op=='lifecycle-change' and post:
     action=field('action',16)
     try:
      result=change(c,action,license_id=field('license_id',36),device_id=field('device_id',100),customer=field('customer',100),product=field('product',100),days=data.get('days'),version=data.get('version'))
     except ValueError: return done(400,{'error':'Invalid lifecycle request'})
     except psycopg.errors.UniqueViolation: return done(409,{'error':'Conflicting license'})
     except psycopg.errors.InvalidTextRepresentation: return done(400,{'error':'Invalid license identifier'})
     return done(200,result)
    if op=='bind-license-device' and post:
     device=field('id',100); code=field('device_code',64)
     if not re.fullmatch(r'(?:[A-F0-9]{5}(?:-[A-F0-9]{5}){4}|[a-f0-9]{64})',code): return done(400,{'error':'Invalid device code'})
     if not q('SELECT id FROM devices WHERE id=%s AND revoked_at IS NULL FOR UPDATE',(device,)).fetchone(): return done(404,{'error':'Device not found'})
     if q('SELECT 1 FROM device_license_binding WHERE device_id=%s AND device_code=%s',(device,code)).fetchone(): return done(200,{'ok':True,'unchanged':True})
     if not q('INSERT INTO device_license_binding VALUES (%s,%s) ON CONFLICT DO NOTHING',(device,code)).rowcount: return done(409,{'error':'Different device binding already exists'})
     return done(200,{'ok':True})
    if op=='queue-license' and post:
     envelope=field('envelope',8192); code=field('device_code',64); device=field('id',100)
     try: license_id, scheme=verify_delivery(envelope,code)
     except ValueError: return done(400,{'error':'Invalid license'})
     if not q('SELECT id FROM devices WHERE id=%s AND revoked_at IS NULL FOR UPDATE',(device,)).fetchone(): return done(404,{'error':'Device not found'})
     if not q('SELECT 1 FROM device_license_binding WHERE device_id=%s AND device_code=%s',(device,code)).fetchone(): return done(403,{'error':'Device binding mismatch'})
     if not q('INSERT INTO license_delivery VALUES (%s,%s,%s,%s,%s) ON CONFLICT(id) DO NOTHING',(license_id,device,code,envelope,now)).rowcount: return done(409,{'error':'License already queued'})
     return done(200,{'id':license_id})
    if op=='create-pair' and post:
     t=secrets.token_urlsafe(18); q('DELETE FROM pairs WHERE expiry<=%s',(now,)); q('INSERT INTO pairs VALUES (%s,%s)',(digest(t),now+600)); return done(200,{'pairing_code':t})
    if op=='devices' and not post:
     rows=q('SELECT d.id,d.label,d.platform,d.app_version,d.last_seen,d.revoked_at,b.device_code AS bound_device_code FROM devices d LEFT JOIN device_license_binding b ON b.device_id=d.id ORDER BY d.label').fetchall()
     for d in rows:
      d['online']=not d['revoked_at'] and now-d['last_seen']<90
      for k in ('last_seen','revoked_at'): d[k]=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(d[k])) if d[k] else None
     return done(200,{'devices':rows})
    if op=='revoke' and post:
     if not q('UPDATE devices SET revoked_at=%s WHERE id=%s AND revoked_at IS NULL',(now,field('id',100))).rowcount: return done(404,{'error':'Device not found'})
     return done(200,{'ok':True})
    return done(404,{'error':'Unknown operation'})
  except psycopg.Error: return self.reply(503,{'error':'Database unavailable'})
