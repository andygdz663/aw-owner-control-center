"""Administrative lifecycle only; no signing or device entitlement enforcement."""
from datetime import timedelta
from uuid import uuid4

def change(c, action, *, license_id=None, device_id=None, customer=None, product=None, days=None, version=None):
    if action not in ('issue','renew','suspend','resume','revoke'):
        raise ValueError('Invalid action')
    if action in ('issue','renew') and (type(days) is not int or days not in (1,7,30)):
        raise ValueError('Invalid duration')
    with c.transaction():
        if action == 'issue':
            if not all(isinstance(v,str) and 1 <= len(v.strip()) <= 100 for v in (device_id,customer,product)):
                raise ValueError('Invalid fields')
            if not device_id.startswith('010c-synthetic-'):
                raise ValueError('Lab device required')
            if not c.execute('SELECT id FROM devices WHERE id=%s AND revoked_at IS NULL FOR UPDATE',(device_id,)).fetchone():
                raise ValueError('Unknown device')
            license_id=str(uuid4())
            row=c.execute("INSERT INTO aw_lifecycle.licenses(id,device_id,customer_label,product,state,expires_at) VALUES (%s,%s,%s,%s,'active',now()+%s) RETURNING version",(license_id,device_id,customer.strip(),product.strip(),timedelta(days=days))).fetchone()
        else:
            if type(version) is not int or version < 1:
                raise ValueError('Expected version required')
            old=c.execute("SELECT state,version FROM aw_lifecycle.licenses WHERE id=%s AND left(device_id,15)='010c-synthetic-' FOR UPDATE",(license_id,)).fetchone()
            if not old or old['version'] != version or old['state']=='revoked':
                raise ValueError('Missing, stale or revoked license')
            state=old['state']
            if action=='renew':
                row=c.execute('UPDATE aw_lifecycle.licenses SET expires_at=greatest(now(),expires_at)+%s,version=version+1 WHERE id=%s RETURNING version',(timedelta(days=days),license_id)).fetchone()
            else:
                if action=='suspend' and state!='active' or action=='resume' and state!='suspended':
                    raise ValueError('Invalid transition')
                target={'suspend':'suspended','resume':'active','revoke':'revoked'}[action]
                row=c.execute('UPDATE aw_lifecycle.licenses SET state=%s,version=version+1 WHERE id=%s RETURNING version',(target,license_id)).fetchone()
        c.execute('INSERT INTO aw_lifecycle.audit(license_id,action,version) VALUES (%s,%s,%s)',(license_id,action,row['version']))
        return {'id':str(license_id),'version':row['version']}

def list_licenses(c):
    return c.execute("SELECT id,device_id,customer_label,product,version,expires_at,CASE WHEN state='active' AND expires_at<=now() THEN 'expired' ELSE state END AS status FROM aw_lifecycle.licenses WHERE left(device_id,15)='010c-synthetic-' ORDER BY created_at DESC LIMIT 200").fetchall()
