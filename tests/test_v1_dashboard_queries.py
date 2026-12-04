"""Real isolated DB query boundaries used by the dashboard."""
import json,os,uuid
from pathlib import Path
from urllib.parse import urlsplit
import psycopg,pytest
from psycopg.rows import dict_row
from api.v1_service import owner
pytestmark=pytest.mark.skipif(os.environ.get('AW_RUN_STAGING_DB_TESTS')!='1',reason='Explicit staging opt-in required')
def test_dashboard_search_and_customer_isolation():
 cfg=json.loads(Path('.env.staging.local').read_text())
 assert urlsplit(cfg['AW_OWNER_DATABASE_URL']).hostname=='ep-silent-math-bfctl18c-pooler.c-5.us-west-2.aws.neon.tech'
 with psycopg.connect(cfg['AW_OWNER_DATABASE_URL'],row_factory=dict_row) as c:
  customers=[]
  for i in range(2):
   customers.append(owner(c,'customer-save',True,{'company':'Synthetic dashboard '+uuid.uuid4().hex},{})['id'])
  registrations=owner(c,'devices',False,{}, {})['devices']
  if registrations:
   d=registrations[0]
   exact=owner(c,'devices',False,{}, {'search':[str(d['id'])]})['devices']
   assert len(exact)==1 and exact[0]['id']==d['id']
   for customer in customers:
    c.execute("INSERT INTO aw_v1.requests(id,device_id,customer_id,product,company,days,state,idempotency_key) VALUES(%s,%s,%s,'protected','Synthetic customer isolation',7,'REJECTED',%s)",(uuid.uuid4(),d['id'],customer,uuid.uuid4()))
  for customer in customers:
   linked=owner(c,'requests',False,{}, {'customer_id':[str(customer)]})['requests']
   assert len(linked)==1 and str(linked[0]['customer_id'])==str(customer)
  assert owner(c,'requests',False,{}, {'search':["%' OR TRUE --"]})['requests']==[]
  c.rollback()  # No dashboard-query fixture records retained.

def test_authorized_qa_exact_lookup_preserves_operational_exclusions():
 cfg=json.loads(Path('.env.staging.local').read_text())
 assert urlsplit(cfg['AW_OWNER_DATABASE_URL']).hostname=='ep-silent-math-bfctl18c-pooler.c-5.us-west-2.aws.neon.tech'
 with psycopg.connect(cfg['AW_OWNER_DATABASE_URL'],row_factory=dict_row) as c:
  label='Authorized AW-License-QA V1 acceptance'
  d=c.execute("SELECT id FROM aw_v1.devices WHERE label=%s",(label,)).fetchone()
  assert d
  r=c.execute("SELECT id FROM aw_v1.requests WHERE device_id=%s ORDER BY created_at DESC LIMIT 1",(d['id'],)).fetchone()
  assert r
  exact=owner(c,'devices',False,{}, {'search':[str(d['id'])]})['devices']
  assert len(exact)==1 and exact[0]['id']==d['id']
  exact=owner(c,'requests',False,{}, {'search':[str(r['id'])]})['requests']
  assert len(exact)==1 and exact[0]['id']==r['id']
  for search in ('',label,str(d['id'])[:8]):
   assert all(x['label']!=label for x in owner(c,'devices',False,{}, {'search':[search]})['devices'])
  for search in ('','AW Internal Test',str(r['id'])[:8]):
   assert all(x['device_id']!=d['id'] for x in owner(c,'requests',False,{}, {'search':[search]})['requests'])
  synthetic=c.execute("SELECT id FROM aw_v1.devices WHERE label='Synthetic V1 QA' LIMIT 1").fetchone()
  if synthetic:
   assert owner(c,'devices',False,{}, {'search':[str(synthetic['id'])]})['devices']==[]
  c.rollback()
