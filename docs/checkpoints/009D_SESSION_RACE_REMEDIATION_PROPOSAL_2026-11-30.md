# 009D — Logout concurrency security review and remediation proposal (2026-11-30)

## Current status
- Authenticated 600-second test PASS at 1 RPS: run https://github.com/andygdz663/aw-owner-control-center/actions/runs/46528817195, 600/600 HTTP 200; p50 682.20 ms, p95 724.58 ms, p99 775.11 ms. Not a broad capacity benchmark.
- Stronger concurrency run https://github.com/andygdz663/aw-owner-control-center/actions/runs/46530955580: 24 overlapping `create-pair` operations during owner logout: 10 HTTP 200, 14 HTTP 401. Ten successful in-flight requests completed after logout response; all 24 strictly subsequent requests were HTTP 401. The run's PASS means subsequent revocation denial, **NOT** transactional linearizability certification.
- Database isolation and local ephemeral signature verification separately passed; signed HTTP delivery and PITR remain unverified.

## Code-level root-cause candidate (requires fix or proof)
In `api/index.py` line 74, owner authentication uses a plain `SELECT 1 FROM sessions WHERE hash=%s AND expiry>%s`. Line 89's `create-pair` mutates `pairs` after that authentication query; line 91's `logout` deletes from `sessions`. Under typical PostgreSQL READ COMMITTED semantics, an operation that authenticated before concurrent logout can continue modifying data without holding a lock on the session row. The observation of response completion ordering alone does not prove a post-logout database commit, but the code does not provide a clear transactional serial-order guarantee. This is a security review finding, not a proven exploit.

## Proposed least-invasive fix (NOT IMPLEMENTED)
- In the *isolated feature branch only*, change the valid owner-session query into a locking read, e.g. `SELECT 1 FROM sessions WHERE hash=%s AND expiry>%s FOR SHARE`; retain the same DB transaction until the privileged operation commits. Logout's `DELETE FROM sessions` then waits for pre-authorized transactions holding shared locks, establishing a DB-level ordering. Check transaction mode and deadlock behavior and add bounded lock timeout where appropriate.
- Add a race test that records transaction-commit ordering, not HTTP response order alone. Check that post-logout operations reject, in-flight operations commit before logout commits, and there are no stuck locks, uncontrolled lock waits, or 5xx errors under 24+ synthetic concurrent privileged operations.
- Repeat controlled load test after a code change, then perform valid signed-license HTTP delivery and isolated point-in-time restore; do not alter production/default branch.

## Authorization boundary
No API code modification is performed by this documentation checkpoint. Backend remediation requires explicit implementation authorization. Existing deployment and production paths remain untouched.

**Release gate: NO-GO.**
