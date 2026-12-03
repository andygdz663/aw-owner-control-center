"""Local synthetic UI acceptance only. Never connects to a database or deployed API."""
import json,time
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from api.v1_products import PRODUCTS
ROOT=Path(__file__).resolve().parents[1]/'public'
DEVICE='00000000-0000-4000-8000-000000000001'
CUSTOMER='00000000-0000-4000-8000-000000000002'
REQUEST='00000000-0000-4000-8000-000000000003'
customers=[dict(id=CUSTOMER,company='Synthetic QA Company',contact='qa@example.invalid',notes='Disposable fixture',status='active')]
devices=[dict(id=DEVICE,label='Synthetic Windows QA',profile_hash='a'*64,device_code='b'*64,product='protected',status='active',connection_status='online',last_seen='2026-12-03T00:00:00Z',preflight_at='2026-12-03T00:00:00Z',active_expiry=int(time.time())+30*86400,active_license_id='synthetic-license',platform='Windows',app_version='Synthetic receiver',integrity_status='unknown',queued=None)]
requests=[dict(id=REQUEST,device_id=DEVICE,device_label='Synthetic Windows QA',customer_id=CUSTOMER,product='protected',company='Synthetic QA Company',days=7,state='REQUESTED',effective_state='REQUESTED',expires=None,license_id=None,delivery_id=None,received_at=None,activated_at=None)]
settings=dict(timezone='America/Tijuana',expiration_days=[7,3,1,0],heartbeat_seconds=90)
notifications=[dict(id=1,kind='PENDING_SIGNING',entity=REQUEST,message='Synthetic pending signing request',created_at='2026-12-03T00:00:00Z',acknowledged_at=None)]
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT),**kw)
 def log_message(self,*a):pass
 def api(self,post=False):
  op=parse_qs(urlsplit(self.path).query).get('op',[''])[0].removeprefix('v1-');body=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0)))) if post else {}
  if op in ('login','session'):data=dict(csrf='a'*64,environment='synthetic-local-fixture')
  elif op=='logout':data={'ok':True}
  elif op=='products':data={'products':PRODUCTS}
  elif op=='settings':data=settings
  elif op=='overview':data={'counts':dict(devices=1,requests=len(requests),customers=len(customers))}
  elif op=='devices':data={'devices':devices}
  elif op=='requests':data={'requests':requests}
  elif op=='customers':data={'customers':customers}
  elif op=='notifications':data={'notifications':notifications}
  elif op in ('audit','export-audit'):data={'events':[dict(id=1,action='SYNTHETIC_UI_FIXTURE',actor='fixture',entity='fixture',detail={},at='2026-12-03T00:00:00Z')]}
  elif op=='payments':data=dict(connected=False,payments=[],reason='Synthetic fixture has no billing connection')
  elif op=='releases':data=dict(releases=[],publication_enabled=False,reason='Signed release certification required')
  elif op=='customer-save':
   body.setdefault('id',CUSTOMER);customers[:]=[body];data={'id':body['id']}
  elif op=='settings-save':settings.update(body);data={'ok':True}
  elif op=='acknowledge':notifications[0]['acknowledged_at']='2026-12-03T00:00:00Z';data={'ok':True}
  elif op=='evaluate-alerts':data={'ok':True}
  elif op=='request':
   data=dict(id=REQUEST,state='REQUESTED');requests[0].update(body,**data,effective_state='REQUESTED')
  elif op=='approve':
   requests[0].update(state='APPROVED',effective_state='APPROVED');data=dict(id=REQUEST,state='APPROVED',signing_request=body,issuer='$HOME/closer-aw-keys/closer_aw_license_manager.py')
  elif op=='reject':
   requests[0].update(state='REJECTED',effective_state='REJECTED');data=dict(id=REQUEST,state='REJECTED')
  elif op=='supersede':
   requests[0].update(state='SUPERSEDED',effective_state='SUPERSEDED');data=dict(id=REQUEST,state='SUPERSEDED')
  elif op=='registration-status':devices[0]['status']=body['status'];data={'ok':True}
  elif op=='pair':data=dict(pairing_code='synthetic-not-valid-anywhere',expires_in=600)
  else:data={'error':'SYNTHETIC_UNSUPPORTED'}
  raw=json.dumps(data).encode();self.send_response(200 if 'error' not in data else 400);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(raw)
 def do_GET(self):
  if urlsplit(self.path).path=='/api':return self.api()
  if urlsplit(self.path).path=='/':
   raw=(ROOT/'index.html').read_text(encoding='utf8').replace('<body>','<body><div class="callout warning" role="status">LOCAL SYNTHETIC UI FIXTURE — no deployed authentication, database or license acceptance</div>').encode()
   self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(raw);return
  super().do_GET()
 def do_POST(self):self.api(True)
if __name__=='__main__':
 print('Synthetic UI fixture only: http://localhost:8842',flush=True)
 ThreadingHTTPServer(('127.0.0.1',8842),Handler).serve_forever()
