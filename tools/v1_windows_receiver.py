"""Current-profile V1 receiver. No owner credentials, signer or automatic activation."""
import base64
import ctypes
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from uuid import UUID
from api.ed25519_license import verify_ed25519
from activate_protected_010p import device_code
from v1_receiver import call,receive

ORIGIN='https://aw-owner-v1-device-gateway-staging.vercel.app'

def profile_hash():
    """Hash the actual Windows access-token SID, never a display name."""
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    advapi=ctypes.WinDLL('advapi32',use_last_error=True)
    kernel.GetCurrentProcess.restype=W.HANDLE
    kernel.CloseHandle.argtypes=[W.HANDLE]
    kernel.LocalFree.argtypes=[ctypes.c_void_p]
    kernel.LocalFree.restype=ctypes.c_void_p
    advapi.OpenProcessToken.argtypes=[W.HANDLE,W.DWORD,ctypes.POINTER(W.HANDLE)]
    advapi.GetTokenInformation.argtypes=[W.HANDLE,ctypes.c_int,ctypes.c_void_p,W.DWORD,ctypes.POINTER(W.DWORD)]
    advapi.ConvertSidToStringSidW.argtypes=[ctypes.c_void_p,ctypes.POINTER(W.LPWSTR)]
    token=W.HANDLE();needed=W.DWORD();sid_text=W.LPWSTR()
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(),8,ctypes.byref(token)):
        raise OSError('Windows token unavailable')
    try:
        advapi.GetTokenInformation(token,1,None,0,ctypes.byref(needed))
        if not 1<=needed.value<=65536:raise OSError('Invalid token information')
        data=ctypes.create_string_buffer(needed.value)
        if not advapi.GetTokenInformation(token,1,data,needed,ctypes.byref(needed)):
            raise OSError('Windows identity unavailable')
        sid=ctypes.cast(data,ctypes.POINTER(ctypes.c_void_p))[0]
        if not advapi.ConvertSidToStringSidW(sid,ctypes.byref(sid_text)):
            raise OSError('Windows SID unavailable')
        return hashlib.sha256(('AW.OwnerControlCenter.V1:'+sid_text.value).encode()).hexdigest()
    finally:
        if sid_text:kernel.LocalFree(ctypes.cast(sid_text,ctypes.c_void_p))
        kernel.CloseHandle(token)

class Blob(ctypes.Structure):
    _fields_=[('length',W.DWORD),('data',ctypes.POINTER(ctypes.c_ubyte))]

def dpapi(raw,entropy,*,decrypt=False):
    """Windows DPAPI CurrentUser, authenticated additional entropy, no UI."""
    crypt=ctypes.WinDLL('crypt32',use_last_error=True)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.LocalFree.argtypes=[ctypes.c_void_p];kernel.LocalFree.restype=ctypes.c_void_p
    raw_buffer=ctypes.create_string_buffer(raw);entropy_buffer=ctypes.create_string_buffer(entropy)
    src=Blob(len(raw),ctypes.cast(raw_buffer,ctypes.POINTER(ctypes.c_ubyte)))
    ent=Blob(len(entropy),ctypes.cast(entropy_buffer,ctypes.POINTER(ctypes.c_ubyte)));out=Blob()
    try:
        if decrypt:
            f=crypt.CryptUnprotectData
            f.argtypes=[ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.c_void_p,W.DWORD,ctypes.POINTER(Blob)]
            ok=f(ctypes.byref(src),None,ctypes.byref(ent),None,None,1,ctypes.byref(out))
        else:
            f=crypt.CryptProtectData
            f.argtypes=[ctypes.POINTER(Blob),W.LPCWSTR,ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.c_void_p,W.DWORD,ctypes.POINTER(Blob)]
            ok=f(ctypes.byref(src),'AW V1 device token',ctypes.byref(ent),None,None,1,ctypes.byref(out))
        if not ok:raise ValueError('DPAPI refused credential operation')
        if out.length>16384:raise ValueError('Invalid DPAPI result size')
        return ctypes.string_at(out.data,out.length)
    finally:
        ctypes.memset(raw_buffer,0,len(raw_buffer))
        if out.data:
            ctypes.memset(out.data,0,out.length)
            kernel.LocalFree(ctypes.cast(out.data,ctypes.c_void_p))

def context(profile,device):
    return hashlib.sha256((ORIGIN+'|'+profile+'|'+device).encode()).digest()

def enroll(path,profile,device,pair_code,*,request=call,protect=dpapi):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    # Exclusive creation prevents replacement of a working enrollment.
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        response=request('enroll',{'code':pair_code,'profile_hash':profile,'device_code':device},'')
        registration=str(UUID(response['id']));token=response['token']
        if not isinstance(token,str) or len(token)!=43:raise ValueError('Invalid enrollment credential')
        protected=protect(token.encode(),context(profile,device))
        state={'version':1,'origin':ORIGIN,'profile_hash':profile,'device_code':device,'registration_id':registration,'protected_token':base64.b64encode(protected).decode()}
        with os.fdopen(fd,'w',encoding='utf-8') as stream:
            fd=None;json.dump(state,stream);stream.flush();os.fsync(stream.fileno())
        return {'state':'ENROLLED','registration_id':registration,'token_storage':'DPAPI-CurrentUser'}
    except Exception:
        if fd is not None:os.close(fd)
        path.unlink(missing_ok=True)
        raise

def load(path,profile,device,*,unprotect=None):
    raw=Path(path).read_bytes()
    if len(raw)>16384:raise ValueError('Oversized enrollment')
    state=json.loads(raw)
    if state.get('version')!=1 or state.get('origin')!=ORIGIN or state.get('profile_hash')!=profile or state.get('device_code')!=device:
        raise ValueError('Enrollment profile or hardware mismatch')
    unprotect=unprotect or (lambda raw,entropy:dpapi(raw,entropy,decrypt=True))
    token=unprotect(base64.b64decode(state['protected_token'],validate=True),context(profile,device)).decode()
    if len(token)!=43:raise ValueError('Invalid stored credential')
    return token

def current_license(path,device):
    path=Path(path)
    if not path.exists():return None
    with path.open('rb') as f:raw=f.read(8193)
    if len(raw)>8192:raise ValueError('Oversized active license')
    value=raw.decode('utf-8');p=json.loads(value)['payload']
    if type(p['issued_at']) is not int or p['issued_at']>time.time():raise ValueError('Invalid active timestamp')
    verify_ed25519(value,device,now=p['issued_at'])
    return value

def main():
    operation=sys.argv[1] if len(sys.argv)==2 else ''
    if operation not in ('identity','self-test','enroll','receive'):raise ValueError('Specify identity, self-test, enroll or receive')
    if os.name!='nt':raise ValueError('Windows profile required')
    profile,device=profile_hash(),device_code()
    if operation=='identity':return {'profile_hash':profile,'device_code':device,'origin':ORIGIN}
    if operation=='self-test':
        entropy=context(profile,device);plain=b'synthetic-dpapi-acceptance'
        protected=dpapi(plain,entropy)
        if dpapi(protected,entropy,decrypt=True)!=plain:raise ValueError('DPAPI roundtrip failed')
        try:dpapi(protected,b'wrong-profile-context',decrypt=True)
        except ValueError:pass
        else:raise ValueError('DPAPI accepted wrong context')
        return {'state':'DPAPI_SELF_TEST_PASSED','profile_hash':profile,'device_code':device}
    root=Path(os.environ['LOCALAPPDATA'])/'AW-QA-Receiver-V1-011';state=root/'enrollment.dpapi.json'
    os.environ['AW_RECEIVER_APPROVED_ORIGIN']=ORIGIN
    if operation=='enroll':
        secret=sys.stdin.readline(256).strip()
        if not 1<=len(secret)<=100:raise ValueError('Invalid pairing credential')
        return enroll(state,profile,device,secret)
    token=load(state,profile,device)
    active=current_license(Path(os.environ['LOCALAPPDATA'])/'Closer AW Protected'/'license.json',device)
    return receive(token,device,root/'inbox',active)

if __name__=='__main__':
    try:print(json.dumps(main()))
    except Exception as exc:
        # Exception messages can contain credentials or paths; report class only.
        print(json.dumps({'error':'RECEIVER_REFUSED','type':type(exc).__name__}),file=sys.stderr)
        sys.exit(1)
