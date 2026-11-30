"""008Q isolated API test runner. Credential values are never printed."""
import os,json,time,hmac,hashlib,base64,struct,urllib.request,urllib.error,concurrent.futures,statistics,uuid
HOST=os.environ.get("AW_008Q_TARGET_HOST","aw-owner-008q-disposable-certification-9fhn6q9sf.vercel.app")
if not (HOST.startswith("aw-owner-008q-disposable-certification-") and HOST.endswith(".vercel.app") and "/" not in HOST and "@" not in HOST):
 raise RuntimeError("Refusing non-disposable deployment host")
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args): raise RuntimeError("redirect blocked")
OPENER=urllib.request.build_opener(NoRedirect)
def env(k):
 v=os.getenv(k,"")
 if not v: raise RuntimeError("Missing configured secret: "+k)
 return v
def otp(secret):
 raw=base64.b32decode(secret+"="*(-len(secret)%8))
 h=hmac.new(raw,struct.pack(">Q",int(time.time())//30),hashlib.sha1).digest()
 o=h[-1]&15
 return str((int.from_bytes(h[o:o+4],"big")&0x7fffffff)%1000000).zfill(6)
def call(op,token="",body=None,method="POST"):
 head={"x-vercel-protection-bypass":env("AW_008Q_VERCEL_BYPASS"),"Content-Type":"application/json","Accept":"application/json"}
 if token:head["Authorization"]="Bearer "+token
 data=json.dumps(body or {}).encode() if method=="POST" else None
 req=urllib.request.Request("https://"+HOST+"/api?op="+op,data=data,headers=head,method=method)
 start=time.perf_counter()
 try:
  with OPENER.open(req,timeout=20) as r:status,ct,raw=r.status,r.headers.get("Content-Type",""),r.read(65536)
 except urllib.error.HTTPError as r:status,ct,raw=r.code,r.headers.get("Content-Type",""),r.read(65536)
 if not ct.lower().startswith("application/json"):raise RuntimeError("Unexpected non-JSON response at "+op+" (HTTP "+str(status)+")")
 return status,json.loads(raw),(time.perf_counter()-start)*1000
def check(op,expected,token="",body=None,method="POST"):
 s,p,t=call(op,token,body,method)
 if s!=expected:raise RuntimeError(op+" expected HTTP "+str(expected)+" received "+str(s))
 return p,t
def percentile(v,p):
 s=sorted(v);return round(s[min(len(s)-1,int((len(s)-1)*p))],2)
def main():
 for k in ("AW_008Q_VERCEL_BYPASS","AW_008Q_OWNER_PASSWORD","AW_008Q_OWNER_TOTP_SECRET"):env(k)
 seconds=int(os.getenv("AW_008Q_LOAD_SECONDS","0"))
 if seconds not in (0,600):raise RuntimeError("Load duration must be 0 or 600")
 report={"deployment":HOST,"checks":{},"limitations":["No signed license fixture; cross-device signed-license isolation not certified","Concurrent logout requires deeper transactional race verification","Neon PITR and restoration are separate tests"]}
 for op,method in (("heartbeat","POST"),("fetch-license","POST"),("devices","GET")):check(op,401,"008q-invalid",method=method)
 report["checks"]["invalid_credentials"]="PASS"
 login,_=check("login",200,body={"password":env("AW_008Q_OWNER_PASSWORD"),"otp":otp(env("AW_008Q_OWNER_TOTP_SECRET"))})
 owner=login["token"]
 try:
  devices={}
  for name in ("A","B"):
   pair,_=check("create-pair",200,owner)
   resp,_=check("enroll",200,body={"code":pair["pairing_code"],"label":"008Q-synthetic-"+name+"-"+uuid.uuid4().hex[:8],"platform":"008Q-test"})
   devices[name]=resp
   check("heartbeat",200,resp["token"],{"app_version":"008Q-test"})
   licensed,_=check("fetch-license",200,resp["token"])
   if not isinstance(licensed.get("licenses"),list):raise RuntimeError("Invalid license list")
  report["checks"]["two_device_enrollment_heartbeat"]="PASS"
  report["checks"]["authenticated_license_fetch"]="PASS (no signed fixture)"
  inventory,_=check("devices",200,owner,method="GET")
  found={d["id"] for d in inventory["devices"]}
  if any(d["id"] not in found for d in devices.values()):raise RuntimeError("Device not visible to owner")
  report["checks"]["owner_inventory"]="PASS"
  check("revoke",200,owner,{"id":devices["A"]["id"]})
  check("heartbeat",401,devices["A"]["token"],{"app_version":"revoked"})
  check("fetch-license",401,devices["A"]["token"])
  check("heartbeat",200,devices["B"]["token"],{"app_version":"active"})
  report["checks"]["revoked_A_active_B"]="PASS"
  with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
   pending=[ex.submit(call,"devices",owner,None,"GET") for _ in range(20)]
   check("logout",200,owner)
   observed=[p.result()[0] for p in pending]
  owner=""
  check("devices",401,login["token"],method="GET")
  check("create-pair",401,login["token"])
  report["checks"]["session_reuse_after_logout"]="PASS"
  report["checks"]["overlapping_logout"]={"responses_200":observed.count(200),"responses_401":observed.count(401),"other":len(observed)-observed.count(200)-observed.count(401)}
  if report["checks"]["overlapping_logout"]["other"]:raise RuntimeError("Unexpected concurrent response")
  if seconds:
   start=time.monotonic(); lat=[]; counts={}
   while time.monotonic()-start<seconds:
    s,p,ms=call("heartbeat",devices["B"]["token"],{"app_version":"008Q-load"})
    counts[str(s)]=counts.get(str(s),0)+1;lat.append(ms)
    time.sleep(max(0,min(1-ms/1000,seconds-(time.monotonic()-start))))
   duration=time.monotonic()-start
   report["load"]={"duration_seconds":round(duration,2),"requests":len(lat),"rps":round(len(lat)/duration,3),"codes":counts,"p50_ms":percentile(lat,.5),"p95_ms":percentile(lat,.95),"p99_ms":percentile(lat,.99)}
   if duration<600 or set(counts)!={"200"}:raise RuntimeError("Authenticated load requirements not met")
 finally:
  if owner:
   try:call("logout",owner)
   except Exception:pass
 print(json.dumps(report,sort_keys=True))
if __name__=="__main__":
 try:main()
 except Exception as e:
  print(json.dumps({"008Q":"FAIL","reason":str(e) if isinstance(e,RuntimeError) else type(e).__name__}))
  raise SystemExit(1)
