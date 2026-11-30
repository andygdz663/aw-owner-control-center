# 008P — Backend source and gateway audit (2026-11-30)

## Evidence
- Isolated deployed Vercel preview `dpl_5m9J5BwQMmG5myhajNvLqMbAoC7Y` reports READY, Git source commit `71f820e0470d68a6b3dfbbf47c653e4d1cea2a1d`, branch `feat/008k-isolated-preview`.
- Reviewed `api/index.py`, `api/runtime_guard.py`, `api/license_verify.py`, `api/mfa.py` on isolated GitHub branch.
- Read-only inspected function definitions and uniqueness indexes on disposable Neon branch `br-snowy-river-bf60b5j0`.

## Verified source properties
- `heartbeat`, `fetch-license`, and `enroll` route through separate device/pairing database URLs and `safe_runtime` restricted-role checks.
- Device gateway heartbeat updates only nonrevoked devices matching the SHA-256 token hash; token hash uniqueness indexes exist.
- Device gateway license fetch joins `license_delivery` on authenticated device ID and excludes revoked devices; the API verifies license signature and device binding before returning valid envelopes.
- Pairing gateway atomically consumes a single-use unexpired pairing hash via `DELETE ... RETURNING`-equivalent rowcount and inserts device; prior concurrent synthetic pairing test accepted only one request.
- Owner login checks password + TOTP and replay state, and stores SHA-256 hashed owner bearer sessions.

## Finding: session revocation race not certified
- `api/index.py` checks owner session with `SELECT 1 FROM sessions WHERE hash=%s AND expiry>%s` before performing a privileged operation.
- Concurrent logout can delete the row after the initial SELECT but before another operation commits. This is a potential in-flight authorization race; exploitability/impact requires isolated concurrent HTTP testing. Do not claim immediate invalidation of already-started requests.
- Prior database-only DELETE/SELECT test was a limited PASS and does not close this finding.

## Outstanding
- Authenticated end-to-end synthetic device A/B API test requires a preview whose backend points to disposable branch and safe synthetic owner/device credentials; current preview points to nondisposable isolated branch, so no authenticated writes were attempted.
- Full concurrent HTTP logout and revocation, authenticated workload, and isolated point-in-time recovery remain pending.
- Neon non-root snapshot creation previously rejected; do not touch root/default branch to bypass this.

**Production release: NO-GO.** All actions read-only in this audit; no production changes or real device pairing.