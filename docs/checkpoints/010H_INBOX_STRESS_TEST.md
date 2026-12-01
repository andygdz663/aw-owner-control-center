# 010H inbox stress test

Local Linux execution using manually copied equivalent source from api/license_inbox.py and api/ed25519_license.py, ephemeral synthetic ED25519 key and temporary directories. Actual recovered signed JSON verified at its signed issuance timestamp with recovered public key.

PASS: newest selection, sequential downgrade rejection, tamper rejection, exact expiry boundary, expired rejection, injected replacement failure preserving prior file and cleaning temp, retry, 1000 repeated batches (0.693 seconds), actual signed fixture verification. FAIL: deterministic concurrent downgrade; older writer paused before replace, newer writer completed, older writer resumed and overwrote newer license.

9/10 checks. No actual network interruption, Windows execution, installed application activation or HTTP tests. Next: cross-process lock spanning comparison and atomic replacement, repeat race and retry tests. Production unchanged. NO-GO for receiver release.
