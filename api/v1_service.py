"""Transactional owner operations; signed artifacts remain immutable."""
import json
import re
import secrets
import time
from datetime import datetime, timezone
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from api.v1_products import PRODUCTS, verify_artifact, renewal_allowed, artifact_issued_at
from api.v1_expiration import expire_pending

class Problem(Exception):
    def __init__(self, status, code):
        self.status, self.code = status, code

def uid(value):
    try:
        return str(UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        raise Problem(400, 'INVALID_ID')

def text(b, key, limit, required=True):
    v = b.get(key, '')
    if not isinstance(v, str) or len(v) > limit or (required and not v.strip()):
        raise Problem(400, 'INVALID_' + key.upper())
    return v.strip()

def audit(c, action, entity, detail=None):
    c.execute('INSERT INTO aw_v1.audit(actor,action,entity,detail) VALUES(%s,%s,%s,%s)',
              ('owner', action, str(entity), json.dumps(detail or {})))

def alert(c, kind, entity, message):
    c.execute('INSERT INTO aw_v1.notifications(dedup_key,kind,entity,message) VALUES(%s,%s,%s,%s) ON CONFLICT(dedup_key) DO NOTHING',
              (kind+':'+str(entity),kind,str(entity),message))

def page(params):
    try:
        offset = int(params.get('offset', ['0'])[0])
        if not 0 <= offset <= 100000: raise ValueError()
        return offset, params.get('search', [''])[0][:200].strip()
    except (ValueError, TypeError):
        raise Problem(400,'INVALID_PAGINATION')

def owner(c, op, post, b, params):
    q = c.execute
    reads = {'products','devices','requests','customers','notifications','audit','settings','payments','releases','overview','export-audit'}
    if op in reads and post or op not in reads and not post:
        raise Problem(405,'METHOD_NOT_ALLOWED')
    offset, search = page(params)
    if op == 'products': return {'products':PRODUCTS}
    if op == 'devices':
        match='%'+search+'%'
        rows=q("SELECT id,label,profile_hash,device_code,product,status,last_seen,preflight_at,active_envelope,active_expiry,platform,app_version FROM aw_v1.devices WHERE (label NOT IN ('Synthetic V1 QA','Synthetic deployed gateway QA','Synthetic expiration','Synthetic lifecycle','Authorized AW-License-QA V1 acceptance') OR (label='Authorized AW-License-QA V1 acceptance' AND id::text=%s)) AND (label ILIKE %s OR id::text ILIKE %s OR device_code ILIKE %s OR profile_hash ILIKE %s OR product ILIKE %s) ORDER BY id LIMIT 50 OFFSET %s",(search,match,match,match,match,match,offset)).fetchall()
        heartbeat=q('SELECT heartbeat_seconds FROM aw_v1.settings WHERE id=1').fetchone()['heartbeat_seconds']
        for d in rows:
            raw=d.pop('active_envelope');d['active_license_id']=None
            if raw:
                try:d['active_license_id']=verify_artifact(d['product'],raw,d['device_code'],now=artifact_issued_at(d['product'],raw))['id']
                except (ValueError,KeyError,TypeError):pass
            d['connection_status']='unknown' if not d['last_seen'] else 'online' if (datetime.now(timezone.utc)-d['last_seen']).total_seconds()<heartbeat and d['status']=='active' else 'offline'
            d['queued']=q("SELECT a.license_id,a.expires,r.state FROM aw_v1.requests r JOIN aw_v1.artifacts a ON a.request_id=r.id WHERE r.device_id=%s AND r.state IN ('QUEUED','RECEIVED') ORDER BY a.expires DESC LIMIT 1",(d['id'],)).fetchone()
            d['integrity_status']='unknown'
        return {'devices':rows,'offset':offset,'limit':50}
    if op == 'pair':
        import hashlib
        profile, code = text(b,'profile_hash',64), text(b,'device_code',64)
        product=b.get('product')
        if product not in ('protected','copilot'): raise Problem(409,'PRODUCT_NOT_CERTIFIED')
        binding_pattern='[a-f0-9]{64}' if product=='protected' else '[A-F0-9]{5}(?:-[A-F0-9]{5}){4}'
        if not re.fullmatch('[a-f0-9]{64}',profile) or not re.fullmatch(binding_pattern,code): raise Problem(400,'INVALID_BINDING')
        if q('SELECT 1 FROM aw_v1.devices WHERE product=%s AND device_code=%s AND profile_hash=%s',(product,code,profile)).fetchone(): raise Problem(409,'PROFILE_ALREADY_REGISTERED')
        token = secrets.token_urlsafe(24)
        q("INSERT INTO aw_v1.pairs(hash,expires_at,label,profile_hash,device_code,product) VALUES(%s,now()+interval '10 minutes',%s,%s,%s,%s)",(hashlib.sha256(token.encode()).hexdigest(),text(b,'label',100),profile,code,product))
        audit(c,'PAIR_PREPARED',profile)
        return {'pairing_code':token,'expires_in':600}
    if op == 'registration-status':
        target = b.get('status')
        if target not in ('active','suspended','revoked'): raise Problem(400,'INVALID_STATUS')
        device = q('SELECT status FROM aw_v1.devices WHERE id=%s FOR UPDATE',(uid(b.get('id')),)).fetchone()
        if not device: raise Problem(404,'DEVICE_NOT_FOUND')
        if device['status']=='revoked': raise Problem(409,'REVOKED_REQUIRES_NEW_REGISTRATION_REVIEW')
        q('UPDATE aw_v1.devices SET status=%s WHERE id=%s',(target,b['id']))
        audit(c,'DEVICE_'+target.upper(),b['id'])
        return {'ok':True,'offline_enforcement':False}
    if op == 'requests':
        match='%'+search+'%'
        customer=params.get('customer_id',[''])[0]
        if customer:customer=uid(customer)
        return {'requests':q("SELECT r.*,d.label AS device_label,a.license_id,a.expires,l.id AS delivery_id,l.received_at,l.activated_at,l.result,CASE WHEN a.expires<=extract(epoch from now()) AND r.state IN ('SIGNED','VERIFIED','QUEUED','RECEIVED','ACTIVATED') THEN 'EXPIRED' ELSE r.state END AS effective_state FROM aw_v1.requests r JOIN aw_v1.devices d ON d.id=r.device_id LEFT JOIN aw_v1.artifacts a ON a.request_id=r.id LEFT JOIN aw_v1.deliveries l ON l.request_id=r.id WHERE (d.label NOT IN ('Synthetic V1 QA','Synthetic deployed gateway QA','Synthetic expiration','Synthetic lifecycle','Authorized AW-License-QA V1 acceptance') OR (d.label='Authorized AW-License-QA V1 acceptance' AND (r.id::text=%s OR r.device_id::text=%s))) AND (r.company ILIKE %s OR r.id::text ILIKE %s OR r.device_id::text ILIKE %s OR a.license_id ILIKE %s OR r.product ILIKE %s) AND (%s='' OR r.customer_id::text=%s) ORDER BY r.created_at DESC,r.id LIMIT 50 OFFSET %s",(search,search,match,match,match,match,match,customer,customer,offset)).fetchall(),'offset':offset,'limit':50}
    if op == 'request':
        key, device = uid(b.get('idempotency_key')), uid(b.get('device_id'))
        company, product, days = text(b,'company',200), b.get('product'), b.get('days')
        if not isinstance(product,str) or product not in PRODUCTS or type(days) is not int or days not in PRODUCTS[product]['durations']: raise Problem(400,'UNSUPPORTED_PRODUCT_OR_DURATION')
        customer = uid(b['customer_id']) if b.get('customer_id') else None
        # Serialize retries and competing requests for a registration.
        d = q('SELECT * FROM aw_v1.devices WHERE id=%s FOR UPDATE',(device,)).fetchone()
        if not d or d['status']!='active' or d['product']!=product: raise Problem(409,'DEVICE_UNAVAILABLE')
        previous=q('SELECT * FROM aw_v1.requests WHERE idempotency_key=%s',(key,)).fetchone()
        if previous:
            if (str(previous['device_id']),previous['product'],previous['days'],previous['company'],str(previous['customer_id']) if previous['customer_id'] else None)!=(device,product,days,company,customer): raise Problem(409,'IDEMPOTENCY_CONFLICT')
            return {'id':previous['id'],'state':previous['state'],'unchanged':True}
        expire_pending(c,device,time.time())
        if q("SELECT 1 FROM aw_v1.requests WHERE device_id=%s AND state IN ('REQUESTED','APPROVED','SIGNED','VERIFIED','QUEUED','RECEIVED')",(device,)).fetchone(): raise Problem(409,'REQUEST_ALREADY_PENDING')
        i=str(uuid4())
        q("INSERT INTO aw_v1.requests(id,device_id,customer_id,product,company,days,state,idempotency_key) VALUES(%s,%s,%s,%s,%s,%s,'REQUESTED',%s)",(i,device,customer,product,company,days,key))
        audit(c,'REQUESTED',i)
        alert(c,'PENDING_SIGNING',i,'License request awaits owner approval and local signing')
        return {'id':i,'state':'REQUESTED'}
    if op in ('approve','reject','import','queue','supersede'):
        i=uid(b.get('id'))
        # Lock device before request for consistent ordering with receiver preflight.
        locator=q('SELECT device_id FROM aw_v1.requests WHERE id=%s',(i,)).fetchone()
        if not locator: raise Problem(404,'REQUEST_NOT_FOUND')
        d=q('SELECT * FROM aw_v1.devices WHERE id=%s FOR UPDATE',(locator['device_id'],)).fetchone()
        r=q('SELECT * FROM aw_v1.requests WHERE id=%s FOR UPDATE',(i,)).fetchone()
        if not d or d['status']!='active': raise Problem(409,'DEVICE_UNAVAILABLE')
        if op=='supersede':
            reason=text(b,'reason',300)
            if r['state']=='SUPERSEDED':return {'id':i,'state':'SUPERSEDED','unchanged':True,'offline_enforcement':False}
            if r['state'] not in ('REQUESTED','APPROVED','SIGNED','VERIFIED','QUEUED','RECEIVED'):raise Problem(409,'INVALID_TRANSITION')
            q("UPDATE aw_v1.requests SET state='SUPERSEDED',version=version+1 WHERE id=%s",(i,));audit(c,'SUPERSEDED',i,{'reason':reason})
            return {'id':i,'state':'SUPERSEDED','offline_enforcement':False,'installed_license_changed':False}
        if op=='approve':
            if r['state'] not in ('REQUESTED','APPROVED'): raise Problem(409,'INVALID_TRANSITION')
            if r['state']=='REQUESTED':
                q("UPDATE aw_v1.requests SET state='APPROVED',version=version+1 WHERE id=%s",(i,));audit(c,'APPROVED',i)
            return {'id':i,'state':'APPROVED','signing_request':{'request_id':i,'product':PRODUCTS[r['product']]['product'],'device':d['device_code'],'company':r['company'],'days':r['days']},'issuer':'$HOME/closer-aw-keys/closer_aw_license_manager.py','instruction':'Sign locally with the existing owner issuer. Upload only its signed output.'}
        if op=='reject':
            if r['state'] not in ('REQUESTED','APPROVED'): raise Problem(409,'INVALID_TRANSITION')
            q("UPDATE aw_v1.requests SET state='REJECTED',version=version+1 WHERE id=%s",(i,));audit(c,'REJECTED',i)
            return {'id':i,'state':'REJECTED'}
        if op=='import':
            envelope=text(b,'envelope',8192)
            try: a=verify_artifact(r['product'],envelope,d['device_code'])
            except ValueError:
                audit(c,'SIGNATURE_REJECTED',i);alert(c,'SIGNATURE_REJECTED',i,'Signed artifact verification failed')
                raise Problem(400,'INVALID_ARTIFACT')
            existing=q('SELECT * FROM aw_v1.artifacts WHERE request_id=%s',(i,)).fetchone()
            if existing:
                if existing['hash']!=a['hash']: raise Problem(409,'ARTIFACT_CONFLICT')
                return {'id':i,'state':r['state'],'unchanged':True}
            if r['state']!='APPROVED': raise Problem(409,'OWNER_APPROVAL_REQUIRED')
            if a['company']!=r['company'] or a['days']!=r['days']: raise Problem(400,'SIGNING_REQUEST_MISMATCH')
            q('INSERT INTO aw_v1.artifacts VALUES(%s,%s,%s,%s,%s,%s)',(i,a['id'],a['hash'],envelope,a['issued'],a['expires']))
            audit(c,'SIGNED',i);audit(c,'VERIFIED',i,{'license_id':a['id']})
            q("UPDATE aw_v1.requests SET state='VERIFIED',version=version+1 WHERE id=%s",(i,))
            return {'id':i,'state':'VERIFIED','license_id':a['id']}
        existing=q('SELECT id FROM aw_v1.deliveries WHERE request_id=%s',(i,)).fetchone()
        if existing: return {'id':existing['id'],'state':r['state'],'unchanged':True}
        if r['state']!='VERIFIED': raise Problem(409,'VERIFIED_ARTIFACT_REQUIRED')
        a=q('SELECT * FROM aw_v1.artifacts WHERE request_id=%s',(i,)).fetchone()
        try: verify_artifact(r['product'],a['envelope'],d['device_code'])
        except ValueError: raise Problem(409,'ARTIFACT_NO_LONGER_VALID')
        if not d['preflight_at'] or (datetime.now(timezone.utc)-d['preflight_at']).total_seconds()>300: raise Problem(409,'CURRENT_RECEIVER_PREFLIGHT_REQUIRED')
        high=q('SELECT max(a.expires) AS expires FROM aw_v1.artifacts a JOIN aw_v1.requests r ON r.id=a.request_id JOIN aw_v1.deliveries l ON l.request_id=r.id WHERE r.device_id=%s AND r.id<>%s',(d['id'],i)).fetchone()['expires'] or 0
        if not renewal_allowed(max(high,d['active_expiry'] or 0),a['expires']):
            audit(c,'DOWNGRADE_REJECTED',i);alert(c,'DOWNGRADE_REJECTED',i,'Renewal would shorten or fail to extend existing access')
            raise Problem(409,'DOWNGRADE_REJECTED')
        delivery=str(uuid4())
        q('INSERT INTO aw_v1.deliveries(id,request_id,device_id,nonce) VALUES(%s,%s,%s,%s)',(delivery,i,d['id'],secrets.token_urlsafe(32)))
        q("UPDATE aw_v1.requests SET state='QUEUED',version=version+1 WHERE id=%s",(i,));audit(c,'QUEUED',i)
        return {'id':delivery,'state':'QUEUED','activation_confirmed':False}
    if op=='customers':
        return {'customers':q("SELECT * FROM aw_v1.customers WHERE company NOT IN ('Synthetic HTTP','Synthetic dashboard acceptance 2026-12-03') AND company ILIKE %s ORDER BY company,id LIMIT 50 OFFSET %s",('%'+search+'%',offset)).fetchall(),'offset':offset,'limit':50}
    if op=='customer-save':
        i=uid(b['id']) if b.get('id') else str(uuid4())
        status=b.get('status','active')
        if status not in ('active','suspended','closed'): raise Problem(400,'INVALID_STATUS')
        q('INSERT INTO aw_v1.customers(id,company,contact,notes,status) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET company=excluded.company,contact=excluded.contact,notes=excluded.notes,status=excluded.status',(i,text(b,'company',200),text(b,'contact',300,False),text(b,'notes',2000,False),status))
        audit(c,'CUSTOMER_SAVED',i);return {'id':i}
    if op in ('audit','export-audit'):
        return {'events':q('SELECT * FROM aw_v1.audit WHERE action ILIKE %s ORDER BY id DESC LIMIT 50 OFFSET %s',('%'+search+'%',offset)).fetchall(),'offset':offset,'limit':50}
    if op=='notifications':
        return {'notifications':q("SELECT n.* FROM aw_v1.notifications n WHERE NOT EXISTS (SELECT 1 FROM aw_v1.devices d WHERE d.label IN ('Synthetic V1 QA','Synthetic deployed gateway QA','Synthetic expiration','Synthetic lifecycle','Authorized AW-License-QA V1 acceptance') AND split_part(n.entity,':',1)=d.id::text) AND NOT EXISTS (SELECT 1 FROM aw_v1.requests r JOIN aw_v1.devices d ON d.id=r.device_id WHERE d.label IN ('Synthetic V1 QA','Synthetic deployed gateway QA','Synthetic expiration','Synthetic lifecycle','Authorized AW-License-QA V1 acceptance') AND n.entity=r.id::text) AND NOT EXISTS (SELECT 1 FROM aw_v1.payments p WHERE (p.account='acct_AwSynthetic' OR p.customer_id='cus_synthetic') AND n.entity=p.invoice_id) ORDER BY n.id DESC LIMIT 50 OFFSET %s",(offset,)).fetchall()}
    if op=='acknowledge':
        if type(b.get('id')) is not int: raise Problem(400,'INVALID_ID')
        if not q('UPDATE aw_v1.notifications SET acknowledged_at=coalesce(acknowledged_at,now()) WHERE id=%s RETURNING id',(b['id'],)).fetchone(): raise Problem(404,'NOTIFICATION_NOT_FOUND')
        audit(c,'NOTIFICATION_ACKNOWLEDGED',b['id']);return {'ok':True}
    if op=='settings': return dict(q('SELECT * FROM aw_v1.settings WHERE id=1').fetchone())
    if op=='settings-save':
        tz=text(b,'timezone',100);days=b.get('expiration_days');heartbeat=b.get('heartbeat_seconds')
        try: ZoneInfo(tz)
        except (ZoneInfoNotFoundError,ValueError): raise Problem(400,'INVALID_TIMEZONE')
        if not isinstance(days,list) or not 1<=len(days)<=10 or any(type(x) is not int or not 0<=x<=90 for x in days) or type(heartbeat) is not int or not 60<=heartbeat<=86400: raise Problem(400,'INVALID_THRESHOLDS')
        q('UPDATE aw_v1.settings SET timezone=%s,expiration_days=%s,heartbeat_seconds=%s WHERE id=1',(tz,sorted(set(days),reverse=True),heartbeat));audit(c,'SETTINGS_CHANGED','1');return {'ok':True}
    if op=='stripe-reconcile':
        from api.v1_stripe import reconcile
        return reconcile(c,text(b,'event_id',100))
    if op=='payments':
        from api.v1_stripe import settings
        try: account,_,_=settings()
        except Problem: return {'connected':False,'environment':'sandbox','reason':'Separate AW Stripe account has not been connected','payments':[],'mrr':None,'clv':None}
        return {'connected':True,'environment':'sandbox','payments':q("SELECT * FROM aw_v1.payments WHERE account=%s AND account<>'acct_AwSynthetic' AND customer_id<>'cus_synthetic' ORDER BY reconciled_at DESC LIMIT 50 OFFSET %s",(account,offset)).fetchall(),'mrr':None,'clv':None}
    if op=='releases': return {'releases':q('SELECT * FROM aw_v1.releases ORDER BY created_at DESC LIMIT 50 OFFSET %s',(offset,)).fetchall(),'publication_enabled':False,'reason':'Signed release certification required'}
    if op=='overview':
        counts={
            'devices':q("SELECT count(*) AS n FROM aw_v1.devices WHERE label NOT IN ('Synthetic V1 QA','Synthetic deployed gateway QA','Synthetic expiration','Synthetic lifecycle','Authorized AW-License-QA V1 acceptance')").fetchone()['n'],
            'requests':q("SELECT count(*) AS n FROM aw_v1.requests r JOIN aw_v1.devices d ON d.id=r.device_id WHERE d.label NOT IN ('Synthetic V1 QA','Synthetic deployed gateway QA','Synthetic expiration','Synthetic lifecycle','Authorized AW-License-QA V1 acceptance')").fetchone()['n'],
            'customers':q("SELECT count(*) AS n FROM aw_v1.customers WHERE company NOT IN ('Synthetic HTTP','Synthetic dashboard acceptance 2026-12-03')").fetchone()['n']
        }
        return {'environment':'staging','counts':counts,'business_metrics':None,'stripe_connected':False}
    if op=='evaluate-alerts':
        settings=q('SELECT * FROM aw_v1.settings WHERE id=1').fetchone();now=time.time()
        for entry in q("SELECT id FROM aw_v1.devices WHERE label NOT IN ('Synthetic V1 QA','Synthetic deployed gateway QA','Synthetic expiration','Synthetic lifecycle','Authorized AW-License-QA V1 acceptance') ORDER BY id").fetchall():
            d=q('SELECT id,last_seen,active_expiry,status FROM aw_v1.devices WHERE id=%s FOR UPDATE',(entry['id'],)).fetchone()
            if d['status']!='active': continue
            expire_pending(c,d['id'],now)
            if d['last_seen'] and now-d['last_seen'].timestamp()>settings['heartbeat_seconds']:
                alert(c,'HEARTBEAT_LOSS',str(d['id'])+':'+str(int(d['last_seen'].timestamp())),'Receiver heartbeat lost')
            if d['active_expiry']:
                for days in sorted(settings['expiration_days']):
                    if d['active_expiry']-now<=days*86400:
                        alert(c,'EXPIRATION',str(d['id'])+':'+str(d['active_expiry'])+':'+str(days),'License expiration threshold reached: '+str(days)+' days');break
        return {'ok':True}
    raise Problem(404,'UNKNOWN_OPERATION')
