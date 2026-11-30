# 008X — GitHub execution gate (2026-11-30)

Issue: https://github.com/andygdz663/aw-owner-control-center/issues/1

## Inspected
- GitHub repo default branch: `main`; selected isolated branch `feat/008k-isolated-preview`.
- The workflow `.github/workflows/008q-certification.yml` and runner `tools/certify_008q.py` are committed on the isolated branch. Runner targets `aw-owner-008q-disposable-certification-9fhn6q9sf.vercel.app`.
- GitHub Actions runs queried for isolated branch: 0 returned. No run IDs or results exist to evaluate.
- GitHub connector exposes GitHub file/issue writes and workflow run reads, but not GitHub Actions environments, secret creation, or workflow dispatch.
- Restricted `aw_owner_api` query of Neon project `odd-tooth-11945646`, branch `br-snowy-river-bf60b5j0`, DB `aw_owner` returned: current role `aw_owner_api`, `008Q-synthetic-%` device count 0, revoked devices 2, active sessions 0. This verifies database connector access to the disposable branch only; it does not demonstrate Vercel runtime branch identity.

## Still unverified
- Correct Vercel effective runtime target / secret scope, environment-secret provisioning in `aw-008q-isolated`, valid authenticated owner login, device A/B HTTP enrollment and isolation, signed-license isolation, concurrent logout, sustained 10-minute authenticated load, and a supported database PITR restoration.
- GitHub workflow has no authenticated test executions. Do not reinterpret old 401 requests as an authenticated pass.

## Required secure handoff
- Authorized GitHub admin must create or verify environment `aw-008q-isolated` and configure `AW_008Q_VERCEL_BYPASS`, `AW_008Q_OWNER_PASSWORD`, `AW_008Q_OWNER_TOTP_SECRET` securely through GitHub settings; do not share values in chat or logs.
- Ensure Vercel runtime actually uses the disposable Neon DB and the same synthetic owner MFA credentials, then trigger isolated certification workflow and collect exact run ID, status and measured results.

**NO-GO; no production/default Neon or coworker-device modifications.**