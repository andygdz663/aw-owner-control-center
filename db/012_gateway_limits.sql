BEGIN;
CREATE TABLE aw_v1.gateway_limits(bucket text PRIMARY KEY,attempts integer NOT NULL,expires_at timestamptz NOT NULL);
CREATE FUNCTION aw_v1.gateway_limit(b text,cap integer) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 DECLARE n integer;
 BEGIN
 INSERT INTO aw_v1.gateway_limits VALUES(b,1,now()+interval '1 minute')
 ON CONFLICT(bucket) DO UPDATE SET
 attempts=CASE WHEN gateway_limits.expires_at<=now() THEN 1 ELSE gateway_limits.attempts+1 END,
 expires_at=CASE WHEN gateway_limits.expires_at<=now() THEN excluded.expires_at ELSE gateway_limits.expires_at END
 RETURNING attempts INTO n;
 RETURN n<=cap;
 END $$;
REVOKE ALL ON FUNCTION aw_v1.gateway_limit(text,integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION aw_v1.gateway_limit(text,integer) TO aw_v1_device,aw_v1_pairing;
COMMIT;
