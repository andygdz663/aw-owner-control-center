"""Device-only receiver: no owner authentication, no signing, no app overwrite."""
import argparse, json, re, sys, urllib.request, urllib.error
from pathlib import Path
from urllib.parse import urlsplit
from api.license_inbox import select_and_stage
from api.ed25519_license import verify_ed25519

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Gateway redirects forbidden")

def origin(value):
    u = urlsplit(value)
    if (u.scheme != "https" or not u.hostname or u.username or u.password
        or u.port is not None or u.path not in ("", "/") or u.query or u.fragment
        or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,63}", u.hostname)
        or (u.hostname.endswith(".vercel.app") and u.hostname != "aw-device-gateway-staging-1jm4yknzn-andygdz93-9655s-projects.vercel.app") or u.hostname == "vercel.app"):
        raise ValueError("Approved custom HTTPS gateway required")
    return "https://" + u.hostname

def call(base, op, payload, token=None):
    if op not in ("enroll", "heartbeat", "fetch-license"):
        raise ValueError("Unsupported operation")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(origin(base) + "/api?op=" + op,
        data=json.dumps(payload).encode(), headers=headers, method="POST")
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=15) as r:
        if r.status != 200 or r.headers.get_content_type() != "application/json":
            raise ValueError("Unexpected gateway response")
        raw = r.read(1024*1024+1)
        if len(raw) > 1024*1024:
            raise ValueError("Oversized gateway response")
        obj = json.loads(raw)
        if not isinstance(obj, dict):
            raise ValueError("Invalid gateway response")
        return obj

def receive(base, token, device, inbox, *, request=call):
    if not re.fullmatch(r"[a-f0-9]{64}", device):
        raise ValueError("Invalid application device code")
    if request(base, "heartbeat", {"app_version":"010Q|device="+device}, token).get("ok") is not True:
        raise ValueError("Heartbeat not acknowledged")
    items = request(base, "fetch-license", {}, token).get("licenses")
    if not isinstance(items, list):
        raise ValueError("Invalid license list")
    candidates = []
    for x in items:
        if not isinstance(x, dict) or x.get("scheme") != "ed25519" or x.get("device_code") != device:
            continue
        raw = x.get("envelope")
        try:
            p = verify_ed25519(raw, device)
            if p["license_id"] == x.get("id"):
                candidates.append(raw)
        except ValueError:
            continue
    return select_and_stage(candidates, device, inbox)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("operation", choices=["enroll","receive"])
    p.add_argument("--origin", required=True)
    p.add_argument("--device")
    p.add_argument("--inbox")
    p.add_argument("--label")
    a = p.parse_args()
    try:
        base = origin(a.origin)
        secret = sys.stdin.readline(1024).strip()
        if not secret or len(secret)>100:
            raise ValueError("Invalid credential")
        if a.operation == "enroll":
            if not a.label or len(a.label)>100:
                raise ValueError("Invalid label")
            r = call(base,"enroll",{"code":secret,"label":a.label,"platform":"Windows"})
            if not re.fullmatch(r"[A-Za-z0-9_-]{32,100}", r.get("token","")):
                raise ValueError("Invalid enrollment response")
            # Stdout consumed by the DPAPI wrapper, never displayed.
            print(json.dumps({"id":r["id"],"token":r["token"]}))
        else:
            print(receive(base,secret,a.device,Path(a.inbox)))
    except urllib.error.HTTPError as e:
        print("Gateway HTTP "+str(e.code),file=sys.stderr)
        sys.exit(1)
    except Exception:
        print("Receiver refused operation",file=sys.stderr)
        sys.exit(1)

if __name__=="__main__":
    main()
