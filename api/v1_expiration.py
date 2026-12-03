"""Audited pending expiration, always under the registration's transaction lock."""
import json

def expire_pending(c, device_id, now):
    rows=c.execute("SELECT r.id,a.license_id FROM aw_v1.requests r JOIN aw_v1.artifacts a ON a.request_id=r.id WHERE r.device_id=%s AND r.state IN ('SIGNED','VERIFIED','QUEUED','RECEIVED') AND a.expires<=%s FOR UPDATE OF r",(device_id,now)).fetchall()
    for r in rows:
        c.execute("UPDATE aw_v1.requests SET state='EXPIRED',version=version+1 WHERE id=%s",(r['id'],))
        c.execute('INSERT INTO aw_v1.audit(actor,action,entity,detail) VALUES(%s,%s,%s,%s)',('system','LICENSE_EXPIRED',str(r['id']),json.dumps({'license_id':r['license_id']})))
        c.execute("INSERT INTO aw_v1.notifications(dedup_key,kind,entity,message) VALUES(%s,'EXPIRED',%s,'Pending signed license expired before activation') ON CONFLICT(dedup_key) DO NOTHING",('EXPIRED:'+str(r['id']),str(r['id'])))
    return len(rows)
