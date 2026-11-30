"""Isolated HTTP session-revocation race test; no secret values in output."""
import os,time,json,concurrent.futures,threading
from certify_008q import call,check,otp,env

def main():
 for k in ("AW_008Q_VERCEL_BYPASS","AW_008Q_OWNER_PASSWORD","AW_008Q_OWNER_TOTP_SECRET"):env(k)
 login,_=check("login",200,body={"password":env("AW_008Q_OWNER_PASSWORD"),"otp":otp(env("AW_008Q_OWNER_TOTP_SECRET"))})
 token=login["token"]
 workers=int(os.getenv("AW_008Q_RACE_WORKERS","8"))
 if workers not in (8,12,24):raise RuntimeError("Invalid isolated race worker count")
 barrier=threading.Barrier(workers+1)
 def pending(_):
  barrier.wait(timeout=15)
  started=time.monotonic()
  status,_,latency=call("create-pair",token)
  return {"status":status,"completed":time.monotonic(),"started":started,"latency":latency}
 try:
  with concurrent.futures.ThreadPoolExecutor(max_workers=workers+1) as pool:
   pending_futures=[pool.submit(pending,i) for i in range(workers)]
   def logout():
    barrier.wait(timeout=15)
    return call("logout",token),time.monotonic()
   logout_f=pool.submit(logout)
   pending_results=[f.result(timeout=45) for f in pending_futures]
   ((logout_status,_,logout_ms),logout_done)=logout_f.result(timeout=45)
  if logout_status!=200:raise RuntimeError("Logout did not succeed (HTTP "+str(logout_status)+")")
  overlap_counts={}
  for x in pending_results:overlap_counts[str(x["status"])]=overlap_counts.get(str(x["status"]),0)+1
  late_successes=sum(1 for x in pending_results if x["status"]==200 and x["completed"]>logout_done)
  with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
   futures=[pool.submit(call,"create-pair",token) for _ in range(24)]
   post=[f.result(timeout=45)[0] for f in futures]
  report={"scenario":str(workers)+" concurrent synthetic pair-creation requests overlapping owner logout; 24 post-logout requests","overlap_status_counts":overlap_counts,"in_flight_successes_completing_after_logout":late_successes,"post_logout_401":post.count(401),"post_logout_unexpected":len(post)-post.count(401),"logout_http":logout_status,"logout_latency_ms":round(logout_ms,2)}
  if report["post_logout_unexpected"] or any(x["status"] not in (200,401) for x in pending_results):raise RuntimeError("Authorization race invariant failed: "+json.dumps(report))
  report["result"]="PASS_POST_LOGOUT_DENIAL; IN_FLIGHT_COMPLETION_REQUIRES_TRANSACTIONAL_REVIEW"
  print(json.dumps(report,sort_keys=True))
 except Exception as e:
  print(json.dumps({"race_test":"FAIL","reason":str(e) if isinstance(e,RuntimeError) else type(e).__name__}))
  raise SystemExit(1)
if __name__=="__main__":main()
