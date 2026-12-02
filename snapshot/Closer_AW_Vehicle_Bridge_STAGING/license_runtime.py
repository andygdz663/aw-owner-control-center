"""Manual popup staging gate; no capture server and no provisioned trust anchor."""
import hashlib, os
from pathlib import Path
from license_gate import verify
TRUSTED_PUBLIC_KEY = None

def device_code():
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Cryptography', 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
        value, _ = winreg.QueryValueEx(key, 'MachineGuid')
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Missing machine identity')
    return hashlib.sha256(('CloserAW.VehicleBridge:' + value.strip().lower()).encode()).hexdigest()

def require_license():
    if TRUSTED_PUBLIC_KEY is None:
        raise ValueError('Staging trust anchor not provisioned')
    path = Path(os.environ['LOCALAPPDATA']) / 'CloserAW-VehicleBridge-010O' / 'license.json'
    with path.open('rb') as stream:
        data = stream.read(8193)
    return verify(data.decode('utf-8'), device_code(), TRUSTED_PUBLIC_KEY)

def launch(root, create_app, report, check=require_license):
    root.withdraw()
    try:
        check()
    except Exception:
        report('Valid Closer AW Popup license required.'); root.destroy(); return False
    create_app(root)
    root.deiconify()
    def recheck():
        try:
            check()
        except Exception:
            root.destroy(); return
        root.after(1000, recheck)
    root.after(1000, recheck)
    root.mainloop()
    return True
