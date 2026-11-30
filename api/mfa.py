import base64, hashlib, hmac, struct, re

def decode_secret(secret):
    if not re.fullmatch(r'[A-Z2-7]{32,128}',secret): raise ValueError('Invalid MFA secret')
    return base64.b32decode(secret+'='*((-len(secret))%8))

def code_at(key, step):
    d=hmac.new(key,struct.pack('>Q',step),hashlib.sha1).digest()
    i=d[-1]&15
    return str((int.from_bytes(d[i:i+4],'big')&0x7fffffff)%1000000).zfill(6)

def matching_step(key, code, now):
    if not re.fullmatch(r'[0-9]{6}',code): return None
    step=int(now)//30
    for s in (step,step-1,step+1):
        if s>=0 and hmac.compare_digest(code_at(key,s),code): return s
    return None
