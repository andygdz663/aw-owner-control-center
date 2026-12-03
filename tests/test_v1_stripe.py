import hashlib,hmac,json,time,os,uuid
from pathlib import Path
from types import SimpleNamespace
import pytest
import psycopg
from psycopg.rows import dict_row
from api.v1_stripe import settings,verified_event,accept,reconcile
from api.v1_service import Problem

@pytest.fixture
def sandbox(monkeypatch):
    monkeypatch.setenv('AW_STRIPE_ACCOUNT_ID','acct_AwSynthetic')
    monkeypatch.setenv('AW_STRIPE_RESTRICTED_KEY','rk_test_fixture')
    monkeypatch.setenv('AW_STRIPE_WEBHOOK_SECRET','whsec_synthetic')

def event(*,live=False,stamp=None,event_id='evt_synthetic',invoice='in_synthetic'):
    raw=json.dumps({'id':event_id,'type':'invoice.paid','livemode':live,'data':{'object':{'id':invoice}}}).encode()
    t=int(time.time()) if stamp is None else stamp
    signature=hmac.new(b'whsec_synthetic',str(t).encode()+b'.'+raw,hashlib.sha256).hexdigest()
    return raw,f't={t},v1={signature}'

def test_separate_account_required(monkeypatch):
    monkeypatch.setenv('AW_STRIPE_ACCOUNT_ID','acct_1Szpx2FD8nsNMfjw')
    with pytest.raises(Problem):settings()

def test_verified_test_webhook(sandbox):
    raw,sig=event();assert verified_event(raw,sig)[1]=='evt_synthetic'

@pytest.mark.parametrize('mode',['modified','old','live','wrong_secret'])
def test_reject_untrusted_events(sandbox,mode):
    raw,sig=event(live=mode=='live',stamp=int(time.time())-600 if mode=='old' else None)
    if mode=='modified':raw+=b' '
    if mode=='wrong_secret':sig='t='+str(int(time.time()))+',v1='+'0'*64
    with pytest.raises(Problem):verified_event(raw,sig)

@pytest.mark.skipif(os.environ.get('AW_RUN_STAGING_DB_TESTS')!='1',reason='Requires explicit isolated staging DB opt-in')
def test_event_and_invoice_deduplication(sandbox):
    cfg=json.loads(Path('.env.staging.local').read_text());suffix=uuid.uuid4().hex
    i='evt_'+suffix;invoice='in_'+suffix;raw,sig=event(event_id=i,invoice=invoice)
    record=json.loads(raw)
    inv={'id':invoice,'livemode':False,'customer':'cus_synthetic','status':'paid','currency':'usd','amount_paid':2999,'period_start':1,'period_end':2}
    client=SimpleNamespace(v1=SimpleNamespace(accounts=SimpleNamespace(retrieve_current=lambda:{'id':'acct_AwSynthetic'}),events=SimpleNamespace(retrieve=lambda x:record),invoices=SimpleNamespace(retrieve=lambda x:inv)))
    with psycopg.connect(cfg['AW_OWNER_DATABASE_URL'],row_factory=dict_row) as c:
        assert not accept(c,raw,sig)['duplicate'];assert accept(c,raw,sig)['duplicate']
        assert not reconcile(c,i,client)['access_granted'];assert reconcile(c,i,client)['unchanged']
        assert c.execute('SELECT count(*) AS n FROM aw_v1.payments WHERE invoice_id=%s',(invoice,)).fetchone()['n']==1
        assert c.execute('SELECT count(*) AS n FROM aw_v1.requests WHERE company=%s',('Stripe synthetic',)).fetchone()['n']==0
