import hashlib,json,os,secrets,time,uuid
from pathlib import Path
from http.server import ThreadingHTTPServer
import http.client,threading
import psycopg
from psycopg.rows import dict_row
import pytest
from api.v1_service import owner,Problem
from api.v1_expiration import expire_pending
from api.v1_limits import login_allowed
from api.index import handler

pytestmark=pytest.mark.skipif(os.environ.get('AW_RUN_STAGING_DB_TESTS')!='1',reason='Explicit staging opt-in required')

@pytest.fixture
def config(monkeypatch):
    cfg=json.loads(Path('.env.staging.local').read_text())
    for k,v in cfg.items():monkeypatch.setenv(k,v)
    return cfg

@pytest.fixture
def c(config):
    c=psycopg.connect(config['AW_OWNER_DATABASE_URL'],row_factory=dict_row)
    try:yield c
    finally:c.rollback();c.close()

def seed(c,*,expires,state='VERIFIED',delivery=False):
    d,r=str(uuid.uuid4()),str(uuid.uuid4());code=uuid.uuid4().hex*2;token=secrets.token_urlsafe(32)
    c.execute("INSERT INTO aw_v1.devices(id,token_hash,label,profile_hash,device_code,product,preflight_at) VALUES(%s,%s,'Synthetic expiration',%s,%s,'protected',now())",(d,hashlib.sha256(token.encode()).hexdigest(),uuid.uuid4().hex*2,code))
    c.execute("INSERT INTO aw_v1.requests(id,device_id,product,company,days,state,idempotency_key) VALUES(%s,%s,'protected','Synthetic expiration',7,%s,%s)",(r,d,state,str(uuid.uuid4())))
    # Historical fixture metadata only; import verification is tested separately.
    c.execute('INSERT INTO aw_v1.artifacts VALUES(%s,%s,%s,%s,%s,%s)',(r,str(uuid.uuid4()),uuid.uuid4().hex*2,'synthetic-metadata-fixture',expires-604800,expires))
    ack=None
    if delivery:
        i=str(uuid.uuid4());nonce=secrets.token_urlsafe(32)
        c.execute('INSERT INTO aw_v1.deliveries(id,request_id,device_id,nonce) VALUES(%s,%s,%s,%s)',(i,r,d,nonce))
        ack=c.execute('SELECT l.id,l.nonce,a.hash FROM aw_v1.deliveries l JOIN aw_v1.artifacts a ON a.request_id=l.request_id WHERE l.id=%s',(i,)).fetchone()
    return d,r,token,ack

def test_expired_pending_request_is_audited_and_releases_renewal_slot(c):
    now=int(time.time());d,r,_,_=seed(c,expires=now-1)
    # Same registration lock used by request creation.
    c.execute('SELECT id FROM aw_v1.devices WHERE id=%s FOR UPDATE',(d,))
    assert expire_pending(c,d,now)==1 and expire_pending(c,d,now)==0
    assert c.execute('SELECT state FROM aw_v1.requests WHERE id=%s',(r,)).fetchone()['state']=='EXPIRED'
    assert c.execute("SELECT count(*) AS n FROM aw_v1.audit WHERE action='LICENSE_EXPIRED' AND entity=%s",(r,)).fetchone()['n']==1
    assert c.execute("SELECT count(*) AS n FROM aw_v1.notifications WHERE kind='EXPIRED' AND entity=%s",(r,)).fetchone()['n']==1
    new=owner(c,'request',True,{'device_id':d,'company':'Synthetic expiration','days':7,'product':'protected','idempotency_key':str(uuid.uuid4())},{})
    assert new['state']=='REQUESTED'

def test_supersede_preserves_artifact_and_rejects_stale_receipt(c,config):
    d,r,token,ack=seed(c,expires=int(time.time())+604800,state='QUEUED',delivery=True)
    first=owner(c,'supersede',True,{'id':r,'reason':'Synthetic canceled staging request'},{});assert first['installed_license_changed'] is False
    assert owner(c,'supersede',True,{'id':r,'reason':'Synthetic retry'}, {})['unchanged']
    assert c.execute('SELECT 1 FROM aw_v1.artifacts WHERE request_id=%s',(r,)).fetchone()
    # Run exact SECURITY DEFINER function in the same transaction to observe the
    # uncommitted fixture; function execution permission is separately tested.
    c.execute('SAVEPOINT fixture')
    # Owner role intentionally cannot invoke the device acknowledgment function.
    with pytest.raises(psycopg.errors.InsufficientPrivilege):c.execute('SELECT aw_v1.receipt(%s,%s,%s,%s,%s)',(hashlib.sha256(token.encode()).hexdigest(),ack['id'],ack['nonce'],ack['hash'],'RECEIVED'))
    c.execute('ROLLBACK TO SAVEPOINT fixture')
    c.commit() # Explicitly synthetic fixture, visible to the separate restricted device role.
    with psycopg.connect(config['AW_DEVICE_DATABASE_URL'],row_factory=dict_row) as device:
        assert device.execute('SELECT aw_v1.receipt(%s,%s,%s,%s,%s) AS ok',(hashlib.sha256(token.encode()).hexdigest(),ack['id'],ack['nonce'],ack['hash'],'RECEIVED')).fetchone()['ok'] is False
    assert c.execute('SELECT received_at FROM aw_v1.deliveries WHERE id=%s',(ack['id'],)).fetchone()['received_at'] is None

def test_supersede_cannot_reset_accepted_delivery_expiration_watermark(c,monkeypatch):
    d,r,_,_=seed(c,expires=int(time.time())+30*86400,state='QUEUED',delivery=True)
    owner(c,'supersede',True,{'id':r,'reason':'Synthetic supersession'}, {})
    new=owner(c,'request',True,{'device_id':d,'company':'Synthetic shorter replacement','days':7,'product':'protected','idempotency_key':str(uuid.uuid4())},{})
    i=new['id'];owner(c,'approve',True,{'id':str(i)},{})
    c.execute("UPDATE aw_v1.requests SET state='VERIFIED' WHERE id=%s",(i,))
    c.execute('INSERT INTO aw_v1.artifacts VALUES(%s,%s,%s,%s,%s,%s)',(i,str(uuid.uuid4()),uuid.uuid4().hex*2,'synthetic-signature-tested-separately',int(time.time()),int(time.time())+7*86400))
    monkeypatch.setattr('api.v1_service.verify_artifact',lambda *args,**kwargs:{})
    with pytest.raises(Problem) as e:owner(c,'queue',True,{'id':str(i)},{})
    assert e.value.code=='DOWNGRADE_REJECTED'

def test_gateway_limit_boundary_without_affecting_live_buckets(config):
    with psycopg.connect(config['AW_DEVICE_DATABASE_URL'],row_factory=dict_row) as db:
        bucket='synthetic-'+uuid.uuid4().hex
        assert all(db.execute('SELECT aw_v1.gateway_limit(%s,3) AS ok',(bucket,)).fetchone()['ok'] for _ in range(3))
        assert db.execute('SELECT aw_v1.gateway_limit(%s,3) AS ok',(bucket,)).fetchone()['ok'] is False
        db.rollback()

def test_configurable_alerts_deduplicate_and_acknowledgment_survives_recheck(c):
    expiry=int(time.time())+2*86400;d,_,_,_=seed(c,expires=expiry)
    c.execute("UPDATE aw_v1.devices SET active_expiry=%s,last_seen=now()-interval '150 seconds' WHERE id=%s",(expiry,d))
    owner(c,'settings-save',True,{'timezone':'America/Tijuana','expiration_days':[7,3,1,0],'heartbeat_seconds':120},{})
    owner(c,'evaluate-alerts',True,{},{});owner(c,'evaluate-alerts',True,{}, {})
    rows=c.execute("SELECT * FROM aw_v1.notifications WHERE entity LIKE %s AND kind IN ('EXPIRATION','HEARTBEAT_LOSS')",(d+':%',)).fetchall()
    assert len(rows)==2
    warning=next(x for x in rows if x['kind']=='EXPIRATION')
    assert warning['dedup_key'].endswith(':3')
    owner(c,'acknowledge',True,{'id':warning['id']},{})
    acknowledged=c.execute('SELECT acknowledged_at FROM aw_v1.notifications WHERE id=%s',(warning['id'],)).fetchone()['acknowledged_at']
    owner(c,'evaluate-alerts',True,{}, {})
    assert c.execute('SELECT acknowledged_at FROM aw_v1.notifications WHERE id=%s',(warning['id'],)).fetchone()['acknowledged_at']==acknowledged
    assert c.execute("SELECT count(*) AS n FROM aw_v1.notifications WHERE entity LIKE %s AND kind='EXPIRATION'",(d+':%',)).fetchone()['n']==1

def test_persistent_login_limit_exact_boundary_and_window_reset(c):
    bucket='synthetic-'+uuid.uuid4().hex;now=1700000000
    assert all(login_allowed(c,now,bucket=bucket) for _ in range(10))
    assert not login_allowed(c,now,bucket=bucket)
    assert not login_allowed(c,now+59,bucket=bucket)
    assert login_allowed(c,now+60,bucket=bucket)

def test_expired_session_rejected_at_http_boundary(config):
    token=secrets.token_urlsafe(32)
    with psycopg.connect(config['AW_OWNER_DATABASE_URL']) as db:
        db.execute('INSERT INTO aw_v1.sessions VALUES(%s,%s)',(hashlib.sha256(token.encode()).hexdigest(),time.time()-1))
    server=ThreadingHTTPServer(('127.0.0.1',0),handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        request=http.client.HTTPConnection(*server.server_address)
        request.request('GET','/api?op=v1-overview',headers={'Cookie':'__Host-aw_owner='+token})
        response=request.getresponse();assert response.status==401;assert json.loads(response.read())['error']=='OWNER_AUTHENTICATION_REQUIRED';request.close()
    finally:server.shutdown();server.server_close();thread.join()
