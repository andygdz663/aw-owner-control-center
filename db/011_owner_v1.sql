-- Additive migration. Apply ONLY on the independently verified V1 child branch.
BEGIN;
CREATE SCHEMA aw_v1;
REVOKE ALL ON SCHEMA aw_v1 FROM PUBLIC;
CREATE TABLE aw_v1.environment (id integer PRIMARY KEY CHECK(id=1), marker text NOT NULL UNIQUE);
INSERT INTO aw_v1.environment VALUES (1,'aw-owner-v1-20261202');
CREATE TABLE aw_v1.sessions (hash text PRIMARY KEY, expiry double precision NOT NULL);
CREATE TABLE aw_v1.login_limits (bucket text PRIMARY KEY, attempts integer NOT NULL, expiry double precision NOT NULL);
CREATE TABLE aw_v1.owner_mfa_state (id integer PRIMARY KEY CHECK(id=1),last_step bigint NOT NULL);
CREATE TABLE aw_v1.customers (
 id uuid PRIMARY KEY, company text NOT NULL CHECK(length(company) BETWEEN 1 AND 200),
 contact text NOT NULL DEFAULT '' CHECK(length(contact)<=300),
 notes text NOT NULL DEFAULT '' CHECK(length(notes)<=2000),
 status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','suspended','closed')),
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE aw_v1.pairs (
 hash text PRIMARY KEY, expires_at timestamptz NOT NULL, used_at timestamptz,
 label text NOT NULL, profile_hash text NOT NULL CHECK(profile_hash ~ '^[a-f0-9]{64}$'),
 device_code text NOT NULL CHECK(device_code ~ '^[a-f0-9]{64}$'), product text NOT NULL CHECK(product='protected')
);
CREATE TABLE aw_v1.devices (
 id uuid PRIMARY KEY, token_hash text NOT NULL UNIQUE, label text NOT NULL,
 profile_hash text NOT NULL, device_code text NOT NULL, product text NOT NULL CHECK(product='protected'),
 status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','suspended','revoked')),
 last_seen timestamptz, preflight_at timestamptz, active_envelope text, active_expiry bigint,
 platform text NOT NULL DEFAULT 'Windows', app_version text NOT NULL DEFAULT '',
 UNIQUE(product,device_code,profile_hash),
 CHECK(profile_hash ~ '^[a-f0-9]{64}$'), CHECK(device_code ~ '^[a-f0-9]{64}$')
);
CREATE TABLE aw_v1.requests (
 id uuid PRIMARY KEY, device_id uuid NOT NULL REFERENCES aw_v1.devices(id),
 customer_id uuid REFERENCES aw_v1.customers(id), product text NOT NULL CHECK(product='protected'),
 company text NOT NULL CHECK(length(company) BETWEEN 1 AND 200), days integer NOT NULL CHECK(days IN(7,30)),
 state text NOT NULL CHECK(state IN ('REQUESTED','APPROVED','SIGNED','VERIFIED','QUEUED','RECEIVED','ACTIVATED','REJECTED','EXPIRED','FAILED','SUPERSEDED')),
 idempotency_key uuid NOT NULL UNIQUE, version integer NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX one_pending_request ON aw_v1.requests(device_id,product)
 WHERE state IN ('REQUESTED','APPROVED','SIGNED','VERIFIED','QUEUED','RECEIVED');
CREATE TABLE aw_v1.artifacts (
 request_id uuid PRIMARY KEY REFERENCES aw_v1.requests(id), license_id text NOT NULL UNIQUE,
 hash text NOT NULL UNIQUE, envelope text NOT NULL CHECK(octet_length(envelope)<=8192),
 issued bigint NOT NULL, expires bigint NOT NULL CHECK(expires>issued)
);
CREATE TABLE aw_v1.deliveries (
 id uuid PRIMARY KEY, request_id uuid NOT NULL UNIQUE REFERENCES aw_v1.artifacts(request_id),
 device_id uuid NOT NULL REFERENCES aw_v1.devices(id), nonce text NOT NULL UNIQUE,
 received_at timestamptz, activated_at timestamptz, result text CHECK(result IN ('ACTIVATED','FAILED')),
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE aw_v1.audit (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, at timestamptz NOT NULL DEFAULT now(),
 actor text NOT NULL, action text NOT NULL, entity text NOT NULL, detail jsonb NOT NULL DEFAULT '{}'
);
CREATE TABLE aw_v1.notifications (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, dedup_key text NOT NULL UNIQUE,
 kind text NOT NULL, entity text NOT NULL, message text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(), acknowledged_at timestamptz
);
CREATE TABLE aw_v1.settings (id integer PRIMARY KEY CHECK(id=1), timezone text NOT NULL DEFAULT 'America/Tijuana',
 expiration_days integer[] NOT NULL DEFAULT ARRAY[7,3,1,0], heartbeat_seconds integer NOT NULL DEFAULT 90 CHECK(heartbeat_seconds BETWEEN 60 AND 86400));
INSERT INTO aw_v1.settings(id) VALUES(1);
CREATE TABLE aw_v1.releases (
 id uuid PRIMARY KEY, product text NOT NULL, version text NOT NULL, channel text NOT NULL CHECK(channel IN ('staging','approved')),
 sha256 text NOT NULL CHECK(sha256 ~ '^[a-f0-9]{64}$'), artifact_reference text NOT NULL,
 certification text NOT NULL DEFAULT 'NOT IMPLEMENTED', created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(product,version,channel)
);
CREATE TABLE aw_v1.stripe_events (
 account text NOT NULL, event_id text NOT NULL, event_type text NOT NULL, object_id text NOT NULL,
 state text NOT NULL CHECK(state IN ('PENDING_RECONCILIATION','RECONCILED','FAILED')), created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(account,event_id)
);
CREATE TABLE aw_v1.payments (
 account text NOT NULL, invoice_id text NOT NULL, customer_id text NOT NULL, subscription_id text,
 status text NOT NULL, currency text NOT NULL, amount_paid bigint NOT NULL,
 period_start bigint, period_end bigint, reconciled_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(account,invoice_id)
);
CREATE INDEX request_history ON aw_v1.requests(created_at DESC,id);
CREATE INDEX delivery_device ON aw_v1.deliveries(device_id,created_at DESC);
CREATE INDEX notification_open ON aw_v1.notifications(created_at DESC) WHERE acknowledged_at IS NULL;
CREATE INDEX audit_history ON aw_v1.audit(at DESC,id);
-- New credentials are provisioned separately; copied legacy tokens grant no V1 access.
CREATE ROLE aw_v1_owner LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE ROLE aw_v1_device LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE ROLE aw_v1_pairing LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
GRANT CONNECT ON DATABASE aw_owner TO aw_v1_owner,aw_v1_device,aw_v1_pairing;
GRANT USAGE ON SCHEMA public,aw_v1 TO aw_v1_owner;
GRANT SELECT,INSERT,DELETE ON aw_v1.sessions TO aw_v1_owner;
GRANT SELECT,INSERT,UPDATE ON aw_v1.login_limits,aw_v1.owner_mfa_state TO aw_v1_owner;
GRANT SELECT ON public.devices,public.device_license_binding TO aw_v1_owner;
GRANT SELECT ON aw_v1.environment TO aw_v1_owner,aw_v1_device,aw_v1_pairing;
GRANT SELECT,INSERT,UPDATE ON aw_v1.customers,aw_v1.pairs,aw_v1.devices,aw_v1.requests,aw_v1.deliveries,
 aw_v1.notifications,aw_v1.settings,aw_v1.releases,aw_v1.stripe_events,aw_v1.payments TO aw_v1_owner;
GRANT SELECT,INSERT ON aw_v1.artifacts,aw_v1.audit TO aw_v1_owner;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA aw_v1 TO aw_v1_owner;
GRANT USAGE ON SCHEMA aw_v1 TO aw_v1_device,aw_v1_pairing;
-- Device access is through narrow SECURITY DEFINER functions only.
CREATE FUNCTION aw_v1.device_get(t text) RETURNS SETOF aw_v1.devices
 LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 SELECT * FROM aw_v1.devices WHERE token_hash=t AND status='active' $$;
CREATE FUNCTION aw_v1.enroll(h text, i uuid, t text, p text, d text) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 DECLARE r aw_v1.pairs;
 BEGIN
 SELECT * INTO r FROM aw_v1.pairs WHERE hash=h AND used_at IS NULL AND expires_at>now() FOR UPDATE;
 IF NOT FOUND OR r.profile_hash<>p OR r.device_code<>d THEN RETURN false; END IF;
 IF EXISTS(SELECT 1 FROM aw_v1.devices WHERE product=r.product AND device_code=d AND profile_hash=p) THEN RETURN false; END IF;
 INSERT INTO aw_v1.devices(id,token_hash,label,profile_hash,device_code,product) VALUES(i,t,r.label,p,d,r.product);
 UPDATE aw_v1.pairs SET used_at=now() WHERE hash=h;
 INSERT INTO aw_v1.audit(actor,action,entity) VALUES('pairing','ENROLLED',i::text);
 RETURN true;
 END $$;
CREATE FUNCTION aw_v1.preflight(t text, e text, expiry bigint, v text) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 BEGIN
 UPDATE aw_v1.devices SET last_seen=now(), preflight_at=now(),active_envelope=e,active_expiry=greatest(active_expiry,expiry),app_version=v
 WHERE token_hash=t AND status='active';
 RETURN FOUND;
 END $$;
CREATE FUNCTION aw_v1.inbox(t text) RETURNS TABLE(id uuid,nonce text,envelope text,hash text,product text,request_id uuid)
 LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 SELECT l.id,l.nonce,a.envelope,a.hash,r.product,r.id FROM aw_v1.deliveries l
 JOIN aw_v1.requests r ON r.id=l.request_id JOIN aw_v1.artifacts a ON a.request_id=r.id
 JOIN aw_v1.devices d ON d.id=l.device_id WHERE d.token_hash=t AND d.status='active'
 AND r.state IN ('QUEUED','RECEIVED') AND a.expires>extract(epoch from now()) ORDER BY a.expires DESC $$;
CREATE FUNCTION aw_v1.receipt(t text, delivery uuid, n text, h text, outcome text) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 DECLARE x record;
 BEGIN
 SELECT l.*,a.hash,a.expires INTO x FROM aw_v1.deliveries l JOIN aw_v1.devices d ON d.id=l.device_id
 JOIN aw_v1.artifacts a ON a.request_id=l.request_id
 WHERE l.id=delivery AND d.token_hash=t AND d.status='active' FOR UPDATE OF l;
 IF NOT FOUND OR x.nonce<>n OR x.hash<>h OR x.expires<=extract(epoch from now()) THEN RETURN false; END IF;
 IF outcome='RECEIVED' THEN
   IF x.received_at IS NOT NULL THEN RETURN true; END IF;
   UPDATE aw_v1.deliveries SET received_at=now() WHERE id=delivery;
   UPDATE aw_v1.requests SET state='RECEIVED',version=version+1 WHERE id=x.request_id AND state='QUEUED';
 ELSIF outcome IN ('ACTIVATED','FAILED') THEN
   IF x.received_at IS NULL THEN RETURN false; END IF;
   IF x.result IS NOT NULL THEN RETURN x.result=outcome; END IF;
   UPDATE aw_v1.deliveries SET result=outcome,activated_at=CASE WHEN outcome='ACTIVATED' THEN now() END WHERE id=delivery;
   UPDATE aw_v1.requests SET state=outcome,version=version+1 WHERE id=x.request_id AND state='RECEIVED';
 ELSE RETURN false;
 END IF;
 INSERT INTO aw_v1.audit(actor,action,entity) VALUES('receiver',outcome,delivery::text);
 RETURN true;
 END $$;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA aw_v1 FROM PUBLIC;
GRANT EXECUTE ON FUNCTION aw_v1.enroll(text,uuid,text,text,text) TO aw_v1_pairing;
GRANT EXECUTE ON FUNCTION aw_v1.device_get(text),aw_v1.preflight(text,text,bigint,text),aw_v1.inbox(text),aw_v1.receipt(text,uuid,text,text,text) TO aw_v1_device;
COMMIT;
