# 009E — Owner session serialization fix: code verified; live redeploy blocked (2026-11-30)

## Authorized scope
User approved implementation/testing of the owner logout authorization race fix **on isolated feature branch only**, explicitly excluding production, the default/root Neon branch, and the three installed computers.

## Pre-fix evidence
- Original HTTP race [46530955580](https://github.com/andygdz663/aw-owner-control-center/actions/runs/46530955580): 24 requests overlapping logout -> 10 HTTP 200, 14 HTTP 401; 10 responses for in-flight successes finished after logout response; 24 post-logout requests all HTTP 401. Response order alone does not prove commit order.
- Authenticated 600-second load [46528817195](https://github.com/andygdz663/aw-owner-control-center/actions/runs/46528817195): 600/600 HTTP 200 at 1 RPS, p95 724.58 ms, before changing the backend.
- Proposed remedial architecture was recorded in checkpoint 009D.

## Failed initial approaches retained as evidence
1. Feature-branch code commit `c50fee08f8fe16da15357bf60cc18722829275f2` implemented `SELECT ... FOR UPDATE` for logout and `FOR SHARE` for privileged reads. Concurrency runs [46532358752](https://github.com/andygdz663/aw-owner-control-center/actions/runs/46532358752) and [46532458193](https://github.com/andygdz663/aw-owner-control-center/actions/runs/46532458193) failed; logout returned HTTP 503.
2. Isolated Neon permission inspection showed `aw_owner_api` has SELECT=true, DELETE=true, UPDATE=false on `public.sessions`. Direct read-only tests proved `FOR SHARE`, `FOR KEY SHARE`, and `FOR UPDATE` each return SQLSTATE 42501 permission denied with that role. With eight workers against the READY `c25bbef546a2df508b1e6d669e7c8b98c6c18827` deployment, run [46532850840](https://github.com/andygdz663/aw-owner-control-center/actions/runs/46532850840) failed: logout HTTP 200, all 8 overlapping operations HTTP 503 and all 24 post-logout operations HTTP 503. The row-lock approach was unusable without expanded database privileges, which were **not** granted.

## Current implementation
- Backend source commit `359a1235649cf0af326f8fc37cc43362e21a8fb0` in `api/index.py` selects `pg_advisory_xact_lock_shared(hashtextextended(session_hash,0))` for ordinary owner requests and `pg_advisory_xact_lock(hashtextextended(session_hash,0))` for logout, using the same session hash. Lock remains held in the existing Psycopg transaction until `done()` commits. Logout deletes the session using already authorized DELETE permission, then commits. After exclusive-lock logout completes, subsequent shared lock readers should find no active session. This is a code-level design claim requiring HTTP/transactional validation, not yet a proven pass.
- Verified directly in disposable Neon, restricted `aw_owner_api` role: both shared and exclusive advisory transaction lock primitives are permitted with no privilege expansion.
- Focused source regression [46533393866](https://github.com/andygdz663/aw-owner-control-center/actions/runs/46533393866) **SUCCESS**, validating Python syntax and expected lock/transaction ordering without credentials. Its initial version [46533305627](https://github.com/andygdz663/aw-owner-control-center/actions/runs/46533305627) failed due to an incorrect test assertion about the number of logout branches; test corrected, production backend unmodified by correction.

## Blocking deployment issue
- Searched disposable Vercel project `prj_AWSqsK7bkuq5SvXC1BPst3q9Fl4U` deployment history for backend commit `359a1235649cf0af326f8fc37cc43362e21a8fb0`; no matching deployment exists as of checkpoint.
- Explicit new **disposable preview** deployment request was rejected by Vercel HTTP **402** `api-deployments-free-per-day`: more than 100 free daily API deployments; retry after 24 hours or resolve account limit. No paid plan was purchased or account settings modified.
- Existing `.github/workflows/008q-race.yml` is currently pinned to an **older** READY deployment `aw-owner-008q-disposable-certification-o0kz8izpd.vercel.app` from `c25bbef...`, **not** the advisory-lock fixed commit. Do **not** interpret new runs pointed at this URL as certification of the new fix. Pin a new deployment URL by exact commit SHA after it becomes READY.
- No successful live authenticated HTTP race test against the advisory-lock fix, and no 600-second post-change load. Full signed-license HTTP fixture and supported isolated PITR recovery remain pending.

## Next actionable steps
1. Wait for isolated Vercel project deployment quota to reset or user-approved billing resolution; confirm READY preview commit `359a1235...` or a later feature-branch commit including that code.
2. Update only isolated race workflow's `AW_008Q_TARGET_HOST` to the verified READY disposable preview hostname, then trigger isolated 8-way and 24-way authorization races; record unexpected HTTP 503/5xx, post-logout strict 401, and transactional ordering evidence. Test concurrent double logout.
3. Rerun 600-second synthetic authenticated heartbeat workload on the newly verified preview; capture latency and errors.
4. Preserve signed-license HTTP delivery and isolated PITR as independent release gates.

**PRODUCTION NO-GO. No default/root Neon changes, production deployment, external real devices or coworker systems were modified. No Vercel billing change authorized.**
