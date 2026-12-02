"""Current-user startup receiver; no owner secrets, no console, no app launch."""
import ctypes as C
from ctypes import wintypes as W
import logging
from logging.handlers import RotatingFileHandler
import time, sys
from pathlib import Path
from device_receiver_qa_gui import STATE, sync, heartbeat

ROOT=Path(__file__).resolve().parent
LOG=ROOT/"receiver-poll.log"
def main():
    kernel=C.WinDLL("kernel32",use_last_error=True)
    kernel.CreateMutexW.argtypes=[C.c_void_p,W.BOOL,W.LPCWSTR]
    kernel.CreateMutexW.restype=W.HANDLE
    kernel.CloseHandle.argtypes=[W.HANDLE]
    mutex=kernel.CreateMutexW(None,False,"Local\\AW-QA-Receiver-010Q")
    err=C.get_last_error()
    if not mutex: return 1
    if err==183:
        kernel.CloseHandle(mutex)
        return 0
    logger=logging.getLogger("receiver")
    logger.setLevel(logging.INFO)
    h=RotatingFileHandler(LOG,maxBytes=256000,backupCount=2,encoding="utf-8")
    fmt=logging.Formatter("%(asctime)sZ %(message)s")
    fmt.converter=time.gmtime
    h.setFormatter(fmt);logger.addHandler(h)
    logger.info("worker started")
    try:
        while True:
            start=time.monotonic()
            if not STATE.exists():
                logger.info("not enrolled")
            else:
                try:
                    heartbeat()
                    logger.info("heartbeat acknowledged")
                    result=sync()
                    logger.info("license sync: %s",result)
                except Exception as e:
                    logger.warning("poll refused or unavailable: %s",type(e).__name__)
            time.sleep(max(1,25-(time.monotonic()-start)))
    finally:
        kernel.CloseHandle(mutex)
    return 0
if __name__=="__main__":
    sys.exit(main())
