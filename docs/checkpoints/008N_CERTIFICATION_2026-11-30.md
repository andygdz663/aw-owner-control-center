# 008N — Isolated certification checkpoint (2026-11-30)

## Scope and isolation
- Test target: `https://aw-owner-isolated-certification-lps4mcacl.vercel.app/api?op=heartbeat`
- Unauthorized heartbeat POSTs only. No credentials, production writes, real-device pairing, or modifications to Neon root/default branch.
- Runner: authorized personal laptop `DESKTOP-HBQRG1H`.

## Verified 10-minute run
- Started: `2026-11-30T21:12:28.8205758Z`
- Finished: `2026-11-30T21:22:29.5785732Z`
- Duration: **600.75 seconds**
- Requests: **617**; rate **1.027 requests/sec**
- Expected HTTP 401: **617**
- Unexpected statuses/errors: **0**
- Client-observed latency: **p50 61.35 ms; p95 79.99 ms; p99 182.99 ms**
- Result: **PASS — sustained unauthorized-heartbeat negative path at low rate**. Not an authenticated throughput/capacity test.
- Evidence on laptop: `%TEMP%\aw-008n-10min-20261130.jsonl` and `%TEMP%\aw-008n-10min-summary-20261130.json`.

## Additional verified 008N evidence
- Prior short 60-request unauthorized test: 60/60 HTTP 401, no unexpected errors, p50 62.1 ms, p95 102.8 ms.
- Disposable Neon branch `br-snowy-river-bf60b5j0`: restricted-role concurrent synthetic session DELETE and validity SELECT returned deletion success and invalid session; subsequent SELECT remained invalid. This is limited SQL-level race evidence, not HTTP-level concurrent logout certification.

## Remaining production blockers
1. Authenticated API workload and device A/B isolation verified end-to-end against an independently isolated backend/database.
2. Concurrent HTTP session revocation and token reuse races.
3. Supported point-in-time recovery and restoration test on an isolated environment. Neon snapshot creation on a non-root branch was rejected; do not use root/default branch as workaround.
4. Production security/recovery release gate remains **NO-GO**.

## Next step
Continue isolated authenticated end-to-end security and recovery testing; do not modify production or pair real devices without explicit authorization.