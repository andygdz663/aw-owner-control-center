-- Draft migration: isolated database only. Administrative records, not signed entitlements.
BEGIN;
CREATE SCHEMA aw_lifecycle;
REVOKE ALL ON SCHEMA aw_lifecycle FROM PUBLIC;
CREATE TABLE aw_lifecycle.licenses (
 id uuid PRIMARY KEY,
 device_id text NOT NULL,
 customer_label text NOT NULL CHECK (length(customer_label) BETWEEN 1 AND 100),
 product text NOT NULL CHECK (length(product) BETWEEN 1 AND 100),
 state text NOT NULL CHECK (state IN ('active','suspended','revoked')),
 expires_at timestamptz NOT NULL,
 version integer NOT NULL DEFAULT 1 CHECK (version > 0),
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX one_open_license ON aw_lifecycle.licenses(device_id,product) WHERE state <> 'revoked';
CREATE TABLE aw_lifecycle.audit (
 event_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 license_id uuid NOT NULL REFERENCES aw_lifecycle.licenses(id),
 action text NOT NULL CHECK (action IN ('issue','renew','suspend','resume','revoke')),
 version integer NOT NULL,
 occurred_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(license_id,version)
);
REVOKE ALL ON ALL TABLES IN SCHEMA aw_lifecycle FROM PUBLIC;
GRANT USAGE ON SCHEMA aw_lifecycle TO aw_owner_api;
GRANT SELECT, INSERT ON aw_lifecycle.licenses TO aw_owner_api;
GRANT UPDATE (state,expires_at,version) ON aw_lifecycle.licenses TO aw_owner_api;
GRANT INSERT, SELECT ON aw_lifecycle.audit TO aw_owner_api;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA aw_lifecycle TO aw_owner_api;
COMMIT;
