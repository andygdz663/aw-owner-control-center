"""Sandbox-only Stripe inbox and read-only reconciliation. No billing writes."""
import os
import re
import stripe
from api.v1_service import Problem,audit,alert

def settings():
    account=os.environ.get('AW_STRIPE_ACCOUNT_ID','')
    key=os.environ.get('AW_STRIPE_RESTRICTED_KEY','')
    secret=os.environ.get('AW_STRIPE_WEBHOOK_SECRET','')
    # Existing Easy finder must never be used by this separate AW integration.
    if not re.fullmatch(r'acct_[A-Za-z0-9]+',account) or account=='acct_1Szpx2FD8nsNMfjw' or not key.startswith('rk_test_') or not secret.startswith('whsec_'):
        raise Problem(503,'SEPARATE_AW_STRIPE_SANDBOX_NOT_CONFIGURED')
    return account,key,secret

def as_dict(value):
    return value if isinstance(value,dict) else value.to_dict()

def verified_event(raw,signature):
    account,key,secret=settings()
    try:
        event=as_dict(stripe.Webhook.construct_event(raw,signature,secret,tolerance=300))
        if event.get('livemode') is not False or event.get('account',account)!=account: raise ValueError()
        if not re.fullmatch(r'evt_[A-Za-z0-9]+',event['id']): raise ValueError()
        obj=event['data']['object']['id']
        if not isinstance(obj,str) or len(obj)>100: raise ValueError()
        return account,event['id'],event['type'],obj
    except (ValueError,KeyError,TypeError,stripe.SignatureVerificationError):
        raise Problem(400,'STRIPE_SIGNATURE_OR_ENVIRONMENT_REJECTED')

def accept(c,raw,signature):
    account,i,kind,obj=verified_event(raw,signature)
    row=c.execute("INSERT INTO aw_v1.stripe_events VALUES(%s,%s,%s,%s,'PENDING_RECONCILIATION',now()) ON CONFLICT(account,event_id) DO NOTHING RETURNING event_id",(account,i,kind,obj)).fetchone()
    return {'received':True,'duplicate':not bool(row),'access_granted':False}

def reconcile(c,event_id,client=None):
    account,key,_=settings()
    if not re.fullmatch(r'evt_[A-Za-z0-9]+',event_id): raise Problem(400,'INVALID_EVENT_ID')
    # Instance client; only GET/retrieve methods are used.
    client=client or stripe.StripeClient(key,stripe_version='2026-11-18.endive',max_network_retries=1)
    r=c.execute('SELECT * FROM aw_v1.stripe_events WHERE account=%s AND event_id=%s FOR UPDATE',(account,event_id)).fetchone()
    if not r: raise Problem(404,'STRIPE_EVENT_NOT_FOUND')
    if r['state']=='RECONCILED': return {'reconciled':True,'unchanged':True,'access_granted':False}
    try:
        identity=as_dict(client.v1.accounts.retrieve_current())
        if identity['id']!=account: raise ValueError()
        event=as_dict(client.v1.events.retrieve(event_id))
        if event['livemode'] is not False or event.get('account',account)!=account or event['type']!=r['event_type'] or event['data']['object']['id']!=r['object_id']: raise ValueError()
        if not event['type'].startswith('invoice.'):
            raise Problem(409,'EVENT_TYPE_REQUIRES_ADAPTER')
        invoice=as_dict(client.v1.invoices.retrieve(r['object_id']))
        if invoice['id']!=r['object_id'] or invoice['livemode'] is not False: raise ValueError()
        customer=invoice.get('customer');customer=customer['id'] if isinstance(customer,dict) else customer
        if not isinstance(customer,str): raise ValueError()
        parent=invoice.get('parent') or {};details=parent.get('subscription_details') or {}
        subscription=details.get('subscription') or invoice.get('subscription')
        if isinstance(subscription,dict):subscription=subscription['id']
        c.execute('INSERT INTO aw_v1.payments(account,invoice_id,customer_id,subscription_id,status,currency,amount_paid,period_start,period_end) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(account,invoice_id) DO UPDATE SET status=excluded.status,amount_paid=excluded.amount_paid,reconciled_at=now()',
                  (account,invoice['id'],customer,subscription,invoice['status'],invoice['currency'],invoice['amount_paid'],invoice.get('period_start'),invoice.get('period_end')))
        c.execute("UPDATE aw_v1.stripe_events SET state='RECONCILED' WHERE account=%s AND event_id=%s",(account,event_id))
        audit(c,'STRIPE_RECONCILED',event_id,{'invoice_id':invoice['id']})
        alert(c,'STRIPE_OWNER_REVIEW',invoice['id'],'Sandbox invoice reconciled; product mapping and owner signing approval still required')
        return {'reconciled':True,'access_granted':False,'signing_request_created':False}
    except Problem: raise
    except (stripe.StripeError,ValueError,KeyError,TypeError): raise Problem(503,'STRIPE_RECONCILIATION_FAILED')
