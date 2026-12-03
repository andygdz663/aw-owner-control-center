-- Replace only the V1 receipt function on the pinned isolated branch.
CREATE OR REPLACE FUNCTION aw_v1.receipt(t text, delivery uuid, n text, h text, outcome text) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 DECLARE x record; registration uuid;
 BEGIN
 SELECT d.id INTO registration FROM aw_v1.devices d WHERE d.token_hash=t AND d.status='active' FOR UPDATE;
 IF NOT FOUND THEN RETURN false; END IF;
 SELECT l.*,a.hash,a.expires,r.state INTO x FROM aw_v1.deliveries l
 JOIN aw_v1.artifacts a ON a.request_id=l.request_id JOIN aw_v1.requests r ON r.id=l.request_id
 WHERE l.id=delivery AND l.device_id=registration FOR UPDATE OF r,l;
 IF NOT FOUND OR x.nonce<>n OR x.hash<>h OR x.expires<=extract(epoch from now())
 OR x.state NOT IN ('QUEUED','RECEIVED','ACTIVATED','FAILED') THEN RETURN false; END IF;
 IF outcome='RECEIVED' THEN
   IF x.received_at IS NOT NULL THEN RETURN true; END IF;
   IF x.state<>'QUEUED' OR x.result IS NOT NULL THEN RETURN false; END IF;
   UPDATE aw_v1.deliveries SET received_at=now() WHERE id=delivery;
   UPDATE aw_v1.requests SET state='RECEIVED',version=version+1 WHERE id=x.request_id;
 ELSIF outcome IN ('ACTIVATED','FAILED') THEN
   IF x.received_at IS NULL THEN RETURN false; END IF;
   IF x.result IS NOT NULL THEN RETURN x.result=outcome; END IF;
   IF x.state<>'RECEIVED' THEN RETURN false; END IF;
   UPDATE aw_v1.deliveries SET result=outcome,activated_at=CASE WHEN outcome='ACTIVATED' THEN now() END WHERE id=delivery;
   UPDATE aw_v1.requests SET state=outcome,version=version+1 WHERE id=x.request_id;
 ELSE RETURN false;
 END IF;
 INSERT INTO aw_v1.audit(actor,action,entity) VALUES('receiver',outcome,delivery::text);
 RETURN true;
 END $$;
REVOKE ALL ON FUNCTION aw_v1.receipt(text,uuid,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION aw_v1.receipt(text,uuid,text,text,text) TO aw_v1_device;
