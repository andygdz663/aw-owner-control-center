# 009A — Isolated certification continuation (2026-11-30)

## Execution scope
GitHub `andygdz663/aw-owner-control-center`, branch `feat/008k-isolated-preview`; separate Vercel test deployment only; Neon project `odd-tooth-11945646`, disposable branch `br-snowy-river-bf60b5j0`. No default/root branch or real installations changed.

## Authenticated sustained load — RUNNING, NOT YET PASSED
Created `.github/workflows/008q-load.yml` and explicitly triggered `certification/trigger-008q-load.txt`. GitHub Actions run [46528817195](https://github.com/andygdz663/aw-owner-control-center/actions/runs/46528817195) was `in_progress` when this checkpoint was written. Authenticated synthetic owner/device preflight plus 600-second B-device heartbeat loop, reporting HTTP code distribution, throughput, p50/p95/p99 latency. No performance results are asserted until GitHub reports completed job/log evidence.

## Device-license database isolation — PASSED AT GATEWAY LEVEL
Invoked `aw_device_gateway.fetch_licenses` using restricted `aw_device_api` on disposable branch. Existing synthetic A and B delivered only their own assigned license row (one each). Revoked 008M synthetic device returned zero rows. Direct `SELECT count(*) FROM public.license_delivery` attempted as `aw_device_api` was denied. This proves database gateway isolation, not an actual signed HTTP delivery: prior stored envelopes were short synthetic placeholders.

## Signature verifier — PASSED IN ISOLATED LOCAL REGRESSION
Added `tests/008q_signed_license_fixture.py`, `.github/workflows/008q-crypto.yml`, and explicit trigger. GitHub Actions run [46529343219](https://github.com/andygdz663/aw-owner-control-center/actions/runs/46529343219) **SUCCESS**: generated ephemeral EC P-521 signing key in GitHub runner, valid SHA-512 ECDSA envelope accepted only for device A; B mismatch, production-pinned public key rejection, expired, future-not-valid, wrong signer and tampered payload rejected. Production key file untouched. **This is not signed HTTP delivery certification.**

## Session race — QUEUED, NOT YET PASSED
Created `tools/certify_008q_race.py` and `.github/workflows/008q-race.yml`, explicitly triggered on isolated branch. GitHub Actions run [46529257002](https://github.com/andygdz663/aw-owner-control-center/actions/runs/46529257002) pending behind 600-second load due shared concurrency group. 24 overlapping privileged synthetic pairing requests with owner logout; subsequent 24 privileged requests must all return HTTP 401. Any successful overlapping request completing after logout is reported for further transactional analysis; not automatically considered a pass.

## Recovery integrity — VERIFIED EXISTING CLONE, NOT PITR
Read-only comparison of existing Neon clone `br-blue-mouse-bf8rx7js` to source disposable child `br-snowy-river-bf60b5j0`. Historical original eight devices / two revoked devices match under stable-fields MD5 checksum. Three historical license deliveries match under full-delivery checksum. Four additional `008Q-synthetic-%` devices in live disposable source appropriately absent in earlier clone. Clone demonstrates historical data integrity, **not** a supported point-in-time recovery operation. `list_snapshots` yielded zero snapshots; `create_snapshot` on non-root had previously been rejected, and connected `create_branch` does not accept a historical timestamp. No restore/finalize/swap attempted.

## Release gate
**Production NO-GO.** Pending completed authenticated 600s workload metrics, stronger logout race results and remediation if needed, full valid signed-license HTTP delivery for device A/B, supported isolated point-in-time recovery and recovery-integrity verification.
