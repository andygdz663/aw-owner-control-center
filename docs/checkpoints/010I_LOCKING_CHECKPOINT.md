# 010I — Locking checkpoint

Implementation commit: 1f686fdc3f2399c502e37e7772cef435c9774c4b.
OS-managed lock spans comparison and atomic replacement. Linux fcntl and Windows msvcrt paths implemented. Earlier conversation reported 100/100 operations and 203 ms on equivalent Linux code with simplified verifier, but no reproducible execution log is attached; treat as unverified until rerun against exact committed source. Windows locking, process termination, interrupted writes and retries require reproducible certification. Next 010J: integrate receiver and test exact code on Windows, then actual isolated HTTP delivery and renewal after Vercel quota resets. No production changes or private keys in repository.
