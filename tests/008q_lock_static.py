"""Source-only checks; runtime HTTP race remains a separate release gate."""
import ast
from pathlib import Path

source=Path("api/index.py").read_text(encoding="utf-8")
ast.parse(source)
compile(source,"api/index.py","exec")
start=source.index("    # Lock per owner-session token until transaction commit.")
finish=source.index("    if op=='bind-license-device' and post:",start)
block=source[start:finish]
assert "pg_advisory_xact_lock(hashtextextended(%s,0))" in block, "Logout must take exclusive advisory lock"
assert "pg_advisory_xact_lock_shared(hashtextextended(%s,0))" in block, "Operations must take shared advisory lock"
assert "(session_hash,)" in block, "Both advisory lock variants must use hashed token"
assert "DELETE FROM sessions WHERE hash=%s AND expiry>%s RETURNING hash" in block
assert "SELECT 1 FROM sessions WHERE hash=%s AND expiry>%s" in block
assert "FOR SHARE" not in block and "FOR UPDATE" not in block, "Role cannot lock rows with FOR"
assert block.index("pg_advisory_xact_lock(")<block.index("DELETE FROM sessions WHERE")
assert block.index("pg_advisory_xact_lock_shared(")<block.index("SELECT 1 FROM sessions WHERE")
assert block.index("if not token:")<block.index("pg_advisory_xact_lock(")
assert "def done(status,obj): c.commit(); return self.reply(status,obj)" in source, "Authorization lock must be released only on commit"
assert source.count("if op=='logout' and post:")==1, "One transactional logout branch expected"
print("PASS: syntax and source authorization-lock invariants; runtime race NOT certified")
