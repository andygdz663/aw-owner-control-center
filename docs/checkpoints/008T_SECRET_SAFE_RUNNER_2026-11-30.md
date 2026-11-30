# 008T — Secret-safe authenticated test runner (2026-11-30)

## What changed (isolated GitHub feature branch ONLY)

- Added `tools/certify_008q.py` on `feat/008k-isolated-preview`, with an **exact hard-coded disposable Vercel deployment hostname** to prevent accidental tests against production.
- Added `.github/workflows/008q-certification.yml` with read-only checkout, no persisted Git credentials, constrained feature-branch execution, dedicated `aw-008q-isolated` environment, and no automatic execution on regular commits. A future `certification/trigger-008q.txt` change on the isolated branch can initiate a smoke test; the `workflow_dispatch` entry is only usable once GitHub recognizes the workflow on its default branch, so **do not rely on manual-dispatch UI yet**.
- Runner reads the three secrets only from process environment: `AW_008Q_VERCEL_BYPASS`, `AW_008Q_OWNER_PASSWORD`, `AW_008Q_OWNER_TOTP_SECRET`. It never prints bearer tokens, TOTP codes, passwords, or bypass keys. The script disables HTTP redirects so credentials cannot be forwarded to another host.
- Test logic: invalid credentials; owner login (local TOTP generation); synthetic A/B pairing and enrollment; authenticated heartbeat and license fetch; owner inventory; revoke A while B remains valid; overlapping owner requests and logout; owner token reuse rejection; optional 600-second authenticated B heartbeat workload with HTTP status distribution and p50/p95/p99.
- No test payloads include real customer data, actual coworker installations, or real activation device codes.

## Activation prerequisites and restrictions

1. Provision the `aw-008q-isolated` GitHub Actions environment and populate its three **environment secrets** (never commit their values). Create/copy a dedicated Vercel deployment protection automation bypass value for this isolated project and obtain exactly the synthetic owner password/TOTP key used by its deployed runtime, not another project. Secure UI secret transfer by an authorized owner is required; connector security checks prevented injecting these values through a remote terminal command.
2. Verify which Vercel environment the target deployment actually uses. Vercel labeled the existing deployment `staging`, while synthetic authentication variables were configured for `preview`. The runtime has not been proven to use those exact expected values. Resolve the target and redeploy if needed before entering GitHub secrets.
3. GitHub Actions billing/permissions must allow jobs to run. Do not weaken deployment protection or publish secrets to logs.
4. Once the environment secrets are configured, write a unique nonce to `certification/trigger-008q.txt` **on the isolated branch only** to trigger a one-time smoke test. Workflow push path is restricted to this file. For the 10-minute test use the workflow manual input `load_test=true` once dispatch is accessible, or an explicit isolated workflow revision. Do not run 10-minute load automatically.
5. Database PITR/restore must be separately performed using Neon's supported isolated restoration mechanism; a child branch clone does **not** certify point-in-time restoration.
6. A/B signed-license isolation needs an authorized synthetic **valid signed fixture**. Empty license lists do not prove license data isolation.

## Results and decision

The runner/workflow have been added to GitHub but **not yet executed with valid secrets**. A remote laptop command that attempted script validation was blocked by tool safety controls. No new authenticated HTTP pass, load result, concurrent revocation pass, or restoration result is claimed.

**Production release: NO-GO**. Existing Vercel production, Neon root/default, and coworkers' installations remain outside scope.
