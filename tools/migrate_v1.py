"""Apply additive V1 migration on its approved child endpoint only."""
import json
from pathlib import Path
from urllib.parse import urlsplit
import psycopg

root=Path(__file__).resolve().parents[1]
config=json.loads((root/'.env.staging.local').read_text())
uri=config['AW_MIGRATION_DATABASE_URL']
expected=config.get('AW_MIGRATION_APPROVED_HOST')
if not expected or urlsplit(uri).hostname!=expected:
    raise SystemExit('Explicit independently verified child endpoint required')
with psycopg.connect(uri) as c:
    if c.execute('SELECT current_database()').fetchone()[0]!='aw_owner':
        raise SystemExit('Unexpected database')
    c.execute((root/'db/011_owner_v1.sql').read_text())
    print('V1 additive migration applied to approved child endpoint')
