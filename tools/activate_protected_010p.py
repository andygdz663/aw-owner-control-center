"""Apply a verified Protected Edition license in the current Windows profile."""
import os, sys, hashlib, tempfile, time
from pathlib import Path
from api.ed25519_license import verify_ed25519
from api.license_inbox import inbox_lock, rank

def device_code():
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SOFTWARE\Microsoft\Cryptography",0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as k:
        guid=winreg.QueryValueEx(k,"MachineGuid")[0]
    if not isinstance(guid,str) or not guid.strip():
        raise ValueError("Device identity unavailable")
    return hashlib.sha256(("CloserAW.AgentToolkit:"+guid.strip().lower()).encode()).hexdigest()

def apply(source, target, device, *, verify=verify_ed25519, replace=os.replace, confirm=None):
    source,target=Path(source),Path(target)
    raw=source.read_bytes()
    if len(raw)>8192: raise ValueError("Oversized license")
    candidate=verify(raw.decode("utf-8"),device)
    target.parent.mkdir(parents=True,exist_ok=True)
    with inbox_lock(target.parent):
        old = None
        if target.exists():
            old=target.read_bytes()
            # Fail closed on invalid existing license; recovery requires manual review.
            # For an expired license, verify its signature at its originally valid issuance time.
            import json
            metadata=json.loads(old)["payload"]
            current=verify(old.decode("utf-8"),device,now=metadata["issued_at"])
            if candidate['license_id']==current['license_id'] and raw==old: return 'unchanged'
            if candidate['expires_at']<=current['expires_at']: return "unchanged"
            backup=target.parent/("license-backup-"+current["license_id"]+".json")
            if backup.exists():
                if backup.read_bytes()!=old: raise ValueError("Backup conflict")
            else:
                with backup.open("xb") as f:
                    f.write(old);f.flush();os.fsync(f.fileno())
        fd,tmp=tempfile.mkstemp(prefix=".license-",dir=target.parent)
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(raw);f.flush();os.fsync(f.fileno())
            replace(tmp,target)
            if target.read_bytes()!=raw: raise ValueError("Installed license mismatch")
            verify(target.read_text(encoding="utf-8"),device)
            if confirm is not None and confirm(candidate) is not True:
                raise ValueError('Application did not accept license')
        except Exception:
            # Restore previous bytes atomically if replacement or application check failed.
            if old is not None:
                rfd, rollback = tempfile.mkstemp(prefix='.rollback-',dir=target.parent)
                try:
                    with os.fdopen(rfd,'wb') as f:
                        f.write(old);f.flush();os.fsync(f.fileno())
                    os.replace(rollback,target)
                    if target.read_bytes()!=old: raise RuntimeError('Rollback verification failed')
                finally:
                    Path(rollback).unlink(missing_ok=True)
            elif target.exists():
                target.unlink()
            raise
        finally:
            Path(tmp).unlink(missing_ok=True)
    return "activated-on-disk"

if __name__=="__main__":
    try:
        if len(sys.argv)!=2: raise ValueError("Specify verified license source")
        target=Path(os.environ["LOCALAPPDATA"])/"Closer AW Protected"/"license.json"
        print(apply(sys.argv[1],target,device_code()))
    except Exception:
        print("Activation refused; inspect license and existing state",file=sys.stderr)
        sys.exit(1)
