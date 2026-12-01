"""Local inbox selection. Never writes installed application files."""
import os
import tempfile
from pathlib import Path
from api.ed25519_license import verify_ed25519

def rank(p):
    return (p["expires_at"], p["issued_at"], p["license_id"])

def select_and_stage(envelopes, device, inbox, *, now=None, public_key=None, replace=os.replace):
    def verify(raw):
        return verify_ed25519(raw, device, now=now, public_key=public_key)
    path = Path(inbox) / "latest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    candidates = []
    for raw in envelopes:
        try:
            candidates.append((rank(verify(raw)), raw))
        except ValueError:
            continue
    if not candidates:
        return "no-valid-license"
    best, raw = max(candidates)
    if path.exists():
        try:
            current = rank(verify(path.read_text(encoding="utf-8")))
        except ValueError:
            current = None
        if current is not None and current >= best:
            return "unchanged"
    fd, tmp = tempfile.mkstemp(prefix=".license-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw.encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return "staged"
