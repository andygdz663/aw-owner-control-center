from http.server import BaseHTTPRequestHandler
import os,json,time,secrets,hashlib,uuid,re
from urllib.parse import urlparse,parse_qs
import psycopg
from psycopg.rows import dict_row
from api.ed25519_license import verify_ed25519, unique_pairs

def verify_delivery(envelope, code):
 if re.fullmatch(r'[a-f0-9]{64}',code):
  p=verify_ed25519(envelope,code)
  return p['license_id'], 'ed25519'
 raise ValueError('Protected Edition only')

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
   data=json.loads(self.rfile.read(n),object_pairs_hook=unique_pairs) if post and n else {}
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
  return self.reply(404,{'error':'Unknown operation'})
