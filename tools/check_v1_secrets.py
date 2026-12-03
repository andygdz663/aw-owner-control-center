"""Check reviewed source for known local staging values without printing them."""
import json,re,subprocess
from pathlib import Path

root=Path(__file__).resolve().parents[1]
paths=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],cwd=root,text=True).splitlines()
cfg=json.loads((root/'.env.staging.local').read_text()) if (root/'.env.staging.local').exists() else {}
secrets=[v for k,v in cfg.items() if any(x in k for x in ('PASSWORD','SECRET','DATABASE_URL')) and len(v)>20]
violations=[]
for name in paths:
    p=root/name
    if not p.is_file():continue
    raw=p.read_bytes()
    if any(v.encode() in raw for v in secrets):violations.append(name+': known staging secret')
    if re.search(rb'-----BEGIN (?:ENCRYPTED |EC |RSA |OPENSSH )?PRIVATE KEY-----',raw):violations.append(name+': private key material')
    if name.startswith('public/') and any(x in raw for x in (b'sessionStorage',b'localStorage',b'Bearer ')) and name in ('public/index.html','public/owner.js','public/owner.css'):violations.append(name+': browser credential storage')
if violations:raise SystemExit('\n'.join(violations))
print('PASS: reviewed source contains no known staging secrets or private keys; active frontend stores no bearer credentials')
