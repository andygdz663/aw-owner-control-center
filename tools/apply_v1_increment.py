"""Apply an allowlisted additive V1 increment with an immutable checksum ledger."""
import argparse,hashlib,json
from pathlib import Path
from urllib.parse import urlsplit
import psycopg

def main():
    a=argparse.ArgumentParser();a.add_argument('version',choices=['013']);args=a.parse_args()
    root=Path(__file__).resolve().parents[1];cfg=json.loads((root/'.env.staging.local').read_text())
    uri=cfg['AW_MIGRATION_DATABASE_URL'];host=urlsplit(uri).hostname
    if host!='ep-silent-math-bfctl18c-pooler.c-5.us-west-2.aws.neon.tech' or host!=cfg['AW_MIGRATION_APPROVED_HOST']:
        raise SystemExit('Pinned child endpoint required')
    migration=root/'db/013_pending_request_safety.sql';body=migration.read_text(encoding='utf-8').encode('utf-8');digest=hashlib.sha256(body).hexdigest()
    with psycopg.connect(uri) as c:
        if c.execute('SELECT current_database()').fetchone()[0]!='aw_owner' or not c.execute("SELECT 1 FROM aw_v1.environment WHERE id=1 AND marker='aw-owner-v1-20261202'").fetchone():raise SystemExit('Wrong environment')
        c.execute('SELECT pg_advisory_xact_lock(11013)')
        c.execute('CREATE TABLE IF NOT EXISTS aw_v1.schema_migrations(version text PRIMARY KEY,sha256 text NOT NULL,applied_at timestamptz NOT NULL DEFAULT now())')
        old=c.execute('SELECT sha256 FROM aw_v1.schema_migrations WHERE version=%s',(args.version,)).fetchone()
        if old:
            if old[0]!=digest:raise SystemExit('Applied migration checksum mismatch')
            print('Migration already applied with matching checksum');return
        c.execute(body.decode('utf-8'))
        c.execute('INSERT INTO aw_v1.schema_migrations(version,sha256) VALUES(%s,%s)',(args.version,digest))
    print('Applied additive V1 increment '+args.version+' on pinned child')

if __name__=='__main__':main()
