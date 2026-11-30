# 009B — Certification run follow-up (2026-11-30)

## Exact GitHub Actions status as observed
- Authenticated 600-second load run https://github.com/andygdz663/aw-owner-control-center/actions/runs/46528817195 was **IN_PROGRESS**, with no final metrics yet. Do not claim it passed.
- Logout-race run https://github.com/andygdz663/aw-owner-control-center/actions/runs/46529257002 transitioned from PENDING to **CANCELLED** before any jobs executed (`fetch_workflow_run_jobs` returned zero jobs). Cancellation **is not** a passing race test.
- Standalone synthetic P-521/ECDSA/SHA-512 signature-verifier run https://github.com/andygdz663/aw-owner-control-center/actions/runs/46529343219 completed **SUCCESS**, seven tests; zero production signing key modification. Not proof of valid signed HTTP delivery.

## SQL gateway/clone results
- Restricted `aw_device_api` SQL gateway returned only own assigned delivery for active Synthetic A and Synthetic B, no delivery for revoked 008M synthetic. Direct `license_delivery` table read denied.
- Recovery clone `br-blue-mouse-bf8rx7js`: original eight device records (including two revoked) and three historical license deliveries match source child `br-snowy-river-bf60b5j0` via independent read-only checksums. Clone integrity ≠ PITR. Neon list_snapshots returned zero; no restore operation authorized or executed.

## Continuation
- A one-time check is configured to inspect the load and, once it completes, explicitly retrigger the isolated race workflow only if no newer successful run exists. No second concurrent race test started against the running load.
- A supported historical point-in-time restore is blocked by current connected Neon actions (non-root snapshot request previously rejected; timestamp-based historical branch creation not exposed). Do not use or modify Neon root/default branch.
- Signed-license HTTP A/B test needs valid owner-approved test signer/envelope, not short placeholder rows. Do not alter pinned production public key.

**NO-GO.** The long-running test result and HTTP concurrency test outcome are pending.