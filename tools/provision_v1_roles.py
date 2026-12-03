"""Provision only newly created V1 roles on the pinned child branch."""
import json, secrets
from pathlib import Path
from urllib.parse import urlsplit,urlunsplit,quote
import psycopg
from psycopg import sql

root=Path(__file__).resolve().parents[1];path=root/'.env.staging.local'
cfg=json.loads(path.read_text());uri=cfg['AW_MIGRATION_DATABASE_URL'];u=urlsplit(uri)
if u.hostname!=cfg.get('AW_MIGRATION_APPROVED_HOST'): raise SystemExit('Child endpoint mismatch')
with psycopg.connect(uri) as c:
    if not c.execute("SELECT 1 FROM aw_v1.environment WHERE marker='aw-owner-v1-20261202'").fetchone(): raise SystemExit('Marker mismatch')
    for key,role in [('AW_OWNER_DATABASE_URL','aw_v1_owner'),('AW_DEVICE_DATABASE_URL','aw_v1_device'),('AW_PAIRING_DATABASE_URL','aw_v1_pairing')]:
        if key in cfg: continue
        password=secrets.token_urlsafe(48)
        c.execute(sql.SQL('ALTER ROLE {} PASSWORD {}').format(sql.Identifier(role),sql.Literal(password)))
        cfg[key]=urlunsplit((u.scheme,quote(role)+':'+quote(password)+'@'+u.hostname,u.path,u.query,''))
path.write_text(json.dumps(cfg),encoding='utf-8')
print('V1 role credentials provisioned locally; existing roles unchanged')
