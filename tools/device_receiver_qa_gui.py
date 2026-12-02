"""QA-only interactive enrollment and receive UI; no owner credentials."""
import ctypes as C
from ctypes import wintypes as W
import json, os, re, uuid, queue, threading, tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from device_receiver import call, receive
from activate_protected_010p import apply, device_code

BASE="https://aw-device-gateway-staging-1jm4yknzn-andygdz93-9655s-projects.vercel.app"
ROOT=Path(__file__).resolve().parent
STATE=ROOT/"enrollment.json"
INBOX=Path(os.environ["LOCALAPPDATA"])/"CloserAW-License-Inbox"
TARGET=Path(os.environ["LOCALAPPDATA"])/"Closer AW Protected"/"license.json"

class Blob(C.Structure):
    _fields_=[("cbData",W.DWORD),("pbData",C.POINTER(C.c_ubyte))]
def protect(data, decrypt=False):
    arr=(C.c_ubyte*len(data)).from_buffer_copy(data)
    inp=Blob(len(data),C.cast(arr,C.POINTER(C.c_ubyte)));out=Blob()
    crypt=C.WinDLL("crypt32",use_last_error=True)
    fn=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    fn.argtypes=[C.POINTER(Blob),C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,W.DWORD,C.POINTER(Blob)]
    fn.restype=W.BOOL
    free=C.WinDLL("kernel32").LocalFree
    free.argtypes=[C.c_void_p];free.restype=C.c_void_p
    if not fn(C.byref(inp),None,None,None,None,1,C.byref(out)):
        raise OSError("Windows credential protection failed")
    try:return C.string_at(out.pbData,out.cbData)
    finally:free(C.cast(out.pbData,C.c_void_p));C.memset(arr,0,len(data))

def enroll(code):
    if STATE.exists():raise ValueError("Existing enrollment preserved")
    if not re.fullmatch(r"[A-Za-z0-9_-]{24}",code):raise ValueError("Invalid pairing code")
    result=call(BASE,"enroll",{"code":code,"label":"QA-HBQRG1H-010P","platform":"Windows"})
    ident=str(uuid.UUID(result["id"]));token=result["token"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}",token):raise ValueError("Invalid response")
    obj={"id":ident,"origin":BASE,"device":device_code(),"token":protect(token.encode("utf-16-le")).hex()}
    with STATE.open("x",encoding="utf-8") as f:json.dump(obj,f);f.flush();os.fsync(f.fileno())
    return ident

def credentials():
    obj=json.loads(STATE.read_text(encoding="utf-8-sig"))
    if obj["origin"]!=BASE or obj["device"]!=device_code():raise ValueError("Enrollment mismatch")
    token=protect(bytes.fromhex(obj["token"]),True).decode("utf-16-le")
    return obj,token

def heartbeat():
    obj,token=credentials()
    if call(BASE,"heartbeat",{"app_version":"010Q|device="+obj["device"]},token).get("ok") is not True:
        raise ValueError("Heartbeat not acknowledged")

def sync():
    obj,token=credentials()
    status=receive(BASE,token,obj["device"],INBOX)
    if status in ("staged","unchanged"):
        return status+" / "+apply(INBOX/"latest.json",TARGET,obj["device"])
    return status

def main():
    w=tk.Tk();w.title("AW Device Receiver - QA");w.geometry("520x290")
    f=ttk.Frame(w,padding=18);f.pack(fill="both",expand=True)
    ttk.Label(f,text="Connect this Windows profile to Owner Control Center").pack(anchor="w")
    ttk.Label(f,text="Create a fresh pairing code in the owner dashboard.").pack(anchor="w",pady=(8,4))
    entry=ttk.Entry(f,show="*",width=36);entry.pack(anchor="w")
    status=tk.StringVar(value="Enrolled" if STATE.exists() else "Not enrolled")
    def pair():
        code=entry.get().strip();entry.delete(0,"end")
        try:status.set("Enrolled: "+enroll(code))
        except Exception:messagebox.showerror("Enrollment","Pairing failed. Check the code or existing registration.")
    def fetch():
        try:status.set(sync())
        except Exception:messagebox.showerror("Receiver","Request or activation refused. No owner credentials required.")
    ttk.Button(f,text="Enroll device",command=pair).pack(anchor="w",pady=5)
    ttk.Button(f,text="Receive and activate",command=fetch).pack(anchor="w",pady=5)
    ttk.Label(f,textvariable=status,wraplength=470).pack(anchor="w",pady=8)
    presence=tk.StringVar(value="Checking connection…")
    ttk.Label(f,textvariable=presence).pack(anchor="w")
    results=queue.Queue()
    def pulse_worker():
        try:
            heartbeat()
            try: results.put("Online — "+sync())
            except Exception: results.put("Online — license sync failed; retrying")
        except Exception:results.put("Offline — heartbeat not acknowledged")
    def poll():
        try:presence.set(results.get_nowait())
        except queue.Empty:w.after(250,poll);return
        w.after(25000,pulse)
    def pulse():
        if not STATE.exists():
            presence.set("Not enrolled");w.after(3000,pulse);return
        threading.Thread(target=pulse_worker,daemon=True).start();w.after(250,poll)
    w.after(0,pulse)
    w.mainloop()

if __name__=="__main__":main()
