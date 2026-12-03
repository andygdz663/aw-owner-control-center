"""Explicit opt-in, pinned isolated database tests; never run against production."""
import json,os,time,uuid,base64
from pathlib import Path
from urllib.parse import urlsplit
import psycopg
from psycopg.rows import dict_row
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from api.v1_service import owner,Problem
from api.v1_gateway import gateway
from api.v1_http import guard
from api.ed25519_license import verify_ed25519

pytestmark=pytest.mark.skipif(os.environ.get('AW_RUN_STAGING_DB_TESTS')!='1',reason='Requires explicit isolated staging DB opt-in')

@pytest.fixture
def config(monkeypatch):
    cfg=json.loads(Path('.env.staging.local').read_text())
    assert urlsplit(cfg['AW_OWNER_DATABASE_URL']).hostname=='ep-silent-math-bfctl18c-pooler.c-5.us-west-2.aws.neon.tech'
    for k,v in cfg.items(): monkeypatch.setenv(k,v)
    return cfg

def connection(cfg,key): return psycopg.connect(cfg[key],row_factory=dict_row,connect_timeout=5)

def test_runtime_roles_and_least_privilege(config,monkeypatch):
    for key,role in [('AW_OWNER_DATABASE_URL','aw_v1_owner'),('AW_DEVICE_DATABASE_URL','aw_v1_device'),('AW_PAIRING_DATABASE_URL','aw_v1_pairing')]:
        with connection(config,key) as c:
            assert guard(c,role)
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                c.execute('DELETE FROM public.devices')
            c.rollback()
    with connection(config,'AW_OWNER_DATABASE_URL') as c:
        assert not guard(c,'aw_v1_device')
        monkeypatch.setenv('AW_ENVIRONMENT_MARKER','wrong-environment')
        assert not guard(c,'aw_v1_owner')

def test_complete_lifecycle_and_safety(config,monkeypatch):
    key=Ed25519PrivateKey.generate();code=uuid.uuid4().hex*2;profile=uuid.uuid4().hex*2
    now=int(time.time())-10
    def make(days,**extra):
        p=dict(product='CloserAW.AgentToolkit',license_id=str(uuid.uuid4()),company='Synthetic V1 acceptance',device=code,issued_at=now,expires_at=now+days*86400);p.update(extra)
        sig=key.sign(json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
        return json.dumps({'payload':p,'signature':base64.b64encode(sig).decode()})
    from api.v1_products import verify_artifact as original
    from api import v1_products
    monkeypatch.setattr(v1_products,'verify_ed25519',lambda raw,dev,**kw:verify_ed25519(raw,dev,public_key=key.public_key(),**kw))
    def call(op,b=None,post=True):
        with connection(config,'AW_OWNER_DATABASE_URL') as c:
            try:return owner(c,op,post,b or {},{})
            except Problem:
                c.commit();raise
    def device(op,b=None,token=''):
        with connection(config,'AW_PAIRING_DATABASE_URL' if op=='enroll' else 'AW_DEVICE_DATABASE_URL') as c:
            return gateway(c,op,b or {},token)
    def rejected(fn,status):
        with pytest.raises(Problem) as e:fn()
        assert e.value.status==status
    rejected(lambda:device('inbox',token='invalid'),401)
    rejected(lambda:device('enroll',{'code':'invalid','profile_hash':profile,'device_code':code}),403)
    pair=call('pair',{'product':'protected','profile_hash':profile,'device_code':code,'label':'Synthetic V1 QA'})
    enrollment=device('enroll',{'code':pair['pairing_code'],'profile_hash':profile,'device_code':code})
    token,registration=enrollment['token'],enrollment['id']
    rejected(lambda:device('enroll',{'code':pair['pairing_code'],'profile_hash':profile,'device_code':code}),403)
    # Same hardware, different profile is separate; duplicate profile is rejected.
    rejected(lambda:call('pair',{'product':'protected','profile_hash':profile,'device_code':code,'label':'Duplicate'}),409)
    second=call('pair',{'product':'protected','profile_hash':uuid.uuid4().hex*2,'device_code':code,'label':'Synthetic second profile'})
    assert second['pairing_code']
    def request(days):
        return {'device_id':registration,'product':'protected','days':days,'company':'Synthetic V1 acceptance','idempotency_key':str(uuid.uuid4())}
    rejected(lambda:call('request',request(1)),400)
    payload=request(7);r=call('request',payload);rid=r['id']
    assert call('request',payload)['unchanged']
    rejected(lambda:call('request',{**payload,'days':30}),409)
    rejected(lambda:call('import',{'id':rid,'envelope':make(7)}),409)
    assert call('approve',{'id':rid})['state']=='APPROVED'
    rejected(lambda:call('import',{'id':rid,'envelope':make(7,device='b'*64)}),400)
    rejected(lambda:call('import',{'id':rid,'envelope':make(7,product='wrong')}),400)
    good=make(7);tampered=good.replace('Synthetic V1 acceptance','Changed')
    rejected(lambda:call('import',{'id':rid,'envelope':tampered}),400)
    assert call('import',{'id':rid,'envelope':good})['state']=='VERIFIED'
    assert call('import',{'id':rid,'envelope':good})['unchanged']
    rejected(lambda:call('queue',{'id':rid}),409)
    # Signed currently active 30-day access prevents seven-day downgrade.
    assert device('preflight',{'active_envelope':make(30),'app_version':'synthetic'},token)['ok']
    rejected(lambda:call('queue',{'id':rid}),409)
    assert any(n['kind']=='DOWNGRADE_REJECTED' for n in call('notifications',post=False)['notifications'])
    # Test longer renewal on a separate freshly enrolled receiver.
    profile2=uuid.uuid4().hex*2;pair=call('pair',{'product':'protected','profile_hash':profile2,'device_code':code,'label':'Synthetic lifecycle'})
    e=device('enroll',{'code':pair['pairing_code'],'profile_hash':profile2,'device_code':code});token,registration=e['token'],e['id']
    device('preflight',{'active_envelope':make(7),'app_version':'synthetic'},token)
    r=call('request',request(30));rid=r['id'];call('approve',{'id':rid});good=make(30)
    call('import',{'id':rid,'envelope':good});delivery=call('queue',{'id':rid})
    assert not delivery['activation_confirmed'];assert call('queue',{'id':rid})['unchanged']
    item=device('inbox',token=token)['deliveries'][0]
    ack={'delivery_id':str(item['id']),'nonce':item['nonce'],'hash':item['hash']}
    rejected(lambda:device('activation',{**ack,'outcome':'ACTIVATED'},token),400)
    rejected(lambda:device('receipt',{**ack,'nonce':'forged'},token),409)
    assert not device('receipt',ack,token)['activation_confirmed']
    assert device('receipt',ack,token)['ok']
    assert call('requests',post=False)['requests'][0]['state']=='RECEIVED'
    observation={'license_loaded':True,'product':'CloserAW.AgentToolkit','license_id':json.loads(good)['payload']['license_id']}
    assert device('activation',{**ack,'outcome':'ACTIVATED','active_envelope':good,'application_observation':observation},token)['activation_confirmed']
    assert device('activation',{**ack,'outcome':'ACTIVATED','active_envelope':good,'application_observation':observation},token)['ok']
    rejected(lambda:device('activation',{**ack,'outcome':'FAILED'},token),409)
    call('registration-status',{'id':registration,'status':'suspended'})
    rejected(lambda:device('inbox',token=token),401)
    call('registration-status',{'id':registration,'status':'active'})
    assert device('inbox',token=token)['deliveries']==[]
    call('registration-status',{'id':registration,'status':'revoked'})
    rejected(lambda:device('inbox',token=token),401)

def test_migration_preserves_legacy_records(config):
    with connection(config,'AW_MIGRATION_DATABASE_URL') as c:
        for table,expected in [('public.devices',20),('public.license_delivery',9),('public.device_license_binding',4),('aw_lifecycle.licenses',2)]:
            assert c.execute('SELECT count(*) AS n FROM '+table).fetchone()['n']==expected
