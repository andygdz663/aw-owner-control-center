import http.client,json,os,secrets,threading,time
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path
import pytest
from api.index import handler as Handler
from api.mfa import code_at,decode_secret

pytestmark=pytest.mark.skipif(os.environ.get('AW_RUN_STAGING_DB_TESTS')!='1',reason='Requires explicit isolated staging DB opt-in')

def test_http_auth_session_csrf_logout_and_errors(monkeypatch):
    cfg=json.loads(Path('.env.staging.local').read_text())
    for k,v in cfg.items():monkeypatch.setenv(k,v)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    def request(op,body=None,headers=None,raw=None):
        c=http.client.HTTPConnection(*server.server_address,timeout=20)
        h={'Content-Type':'application/json','Origin':cfg['AW_OWNER_ORIGIN'],**(headers or {})}
        c.request('POST' if body is not None or raw is not None else 'GET','/api?op='+op,body=raw if raw is not None else json.dumps(body) if body is not None else None,headers=h)
        r=c.getresponse();data=json.loads(r.read());status=r.status;rh=dict(r.getheaders());c.close();return status,data,rh
    try:
        assert request('v1-overview')[0]==401
        assert request('v1-overview',headers={'Cookie':'__Host-aw_owner='+'a'*43})[0]==401
        assert request('login',{},headers={'Origin':'https://evil.example'})[0]==403
        assert request('login',raw='{"password":"a","password":"b"}')[0]==400
        assert request('login',{'password':'invalid','otp':'123456'})[0]==401
        assert request('v1-device-inbox',{})[0]==401
        otp=code_at(decode_secret(cfg['AW_OWNER_TOTP_SECRET']),int(time.time())//30)
        status,data,headers=request('login',{'password':cfg['AW_OWNER_PASSWORD'],'otp':otp})
        assert status==200
        assert 'token' not in data
        assert all(x in headers['Set-Cookie'] for x in ('Secure','HttpOnly','SameSite=Strict'))
        auth={'Cookie':headers['Set-Cookie'].split(';')[0],'X-CSRF-Token':data['csrf']}
        assert request('login',{'password':cfg['AW_OWNER_PASSWORD'],'otp':otp})[0]==401
        assert request('session',headers=auth)[0]==200
        assert request('v1-overview',headers=auth)[0]==200
        assert request('v1-registration-status',{'id':'00000000-0000-0000-0000-000000000000','status':'revoked'},headers=auth)[0]==404
        assert request('v1-customer-save',{'company':'Synthetic HTTP'},headers={'Cookie':auth['Cookie']})[0]==403
        assert request('v1-customer-save',{'company':'Synthetic HTTP'},headers=auth)[0]==200
        assert request('v1-customers',headers=auth)[0]==200
        assert request('v1-settings-save',{'timezone':'Wrong/Zone'},headers=auth)[0]==400
        assert request('v1-payments',headers=auth)[1]['connected'] is False
        assert request('stripe-webhook',{'id':'evt_fixture'})[0]==503
        assert request('queue-license',{},headers=auth)[0]==409
        assert request('v1-overview',raw='x'*16385,headers=auth)[0]==413
        # Earlier reads may finish, but every read begun after logout commits is rejected.
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda _:request('v1-overview',headers=auth)[0],range(4)))
            assert results==[200]*4
        assert request('logout',{},headers=auth)[0]==200
        with ThreadPoolExecutor(max_workers=4) as pool:
            assert list(pool.map(lambda _:request('v1-overview',headers=auth)[0],range(4)))==[401]*4
        assert request('logout',{},headers=auth)[0]==401
    finally:
        server.shutdown();server.server_close();thread.join()
