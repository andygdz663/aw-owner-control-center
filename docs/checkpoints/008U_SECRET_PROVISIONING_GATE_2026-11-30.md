# 008U — Approved certification execution / secret provisioning gate

Date: 2026-11-30

## Authorization and scope
Owner approved execution of isolated certification. Production, original Neon root/default branch, and coworker devices remain excluded.

## Verified
- The separate Vercel test deployment `dpl_GJVhxoUpjJiZY9seiLGXxGhNDZyA` is `READY`, but reports target `staging`.
- The Vercel test project has `AW_OWNER_PASSWORD`, `AW_OWNER_TOTP_SECRET`, and three restricted DB URLs for `preview`; `production` target has password and three DB URLs but **no** TOTP secret. The role-specific URLs were provisioned for Neon disposable branch `br-snowy-river-bf60b5j0` earlier, but effective staging deployment environment remains unverified.
- Isolated GitHub runner and workflow exist at `tools/certify_008q.py` and `.github/workflows/008q-certification.yml` on `feat/008k-isolated-preview`.
- Authorized personal laptop online, but `gh`, `py`, and `git` commands were not found in its current PowerShell PATH. Remote tools cannot be used as a verified authenticated GitHub Actions secret-management path.
- Connected GitHub tools expose file commits and workflow-run reads but no GitHub repository/environment-secret creation action. No verified safe API route to deliver credentials to the `aw-008q-isolated` GitHub environment is available.

## Required manual security boundary
An authorized GitHub administrator must create GitHub Actions environment `aw-008q-isolated` and set three encrypted environment secrets **in GitHub UI**, not in chat, terminal command arguments, logs or repo files: `AW_008Q_VERCEL_BYPASS`, `AW_008Q_OWNER_PASSWORD`, `AW_008Q_OWNER_TOTP_SECRET`. Values must match the intended isolated Vercel deployment, with a dedicated automation bypass restricted to this disposable project. Resolve the `staging` vs `preview` target ambiguity and redeploy before triggering workflow.

## Execution status
No authenticated E2E tests, owner logout races, ten-minute authenticated load, or supported Neon point-in-time recovery were run in this step. No secret values were exposed. Do not claim completed certification. **Production release NO-GO**.
