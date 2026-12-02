"""Explicit, offline, atomic import of an already signed Vehicle Bridge license.

No key generation, signing, enrollment, network calls, or production changes.
"""
import os
import tempfile
from pathlib import Path
from license_gate import verify

MAX_BYTES = 8192

def import_signed_license(source, destination, *, device, trusted_public_key, now=None):
    if trusted_public_key is None or len(trusted_public_key) != 32:
        raise ValueError('Approved Vehicle Bridge public key required')
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve():
        raise ValueError('Source and destination must differ')
    data = source.read_bytes()
    if len(data) > MAX_BYTES:
        raise ValueError('License too large')
    verify(data.decode('utf-8'), device, trusted_public_key, now=now)
    # Existing entitlement remains intact unless verification and replacement succeed.
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='wb', dir=destination.parent, prefix='.license-', suffix='.tmp', delete=False) as f:
            tmp = Path(f.name)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, destination)
        tmp = None
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
    return destination
