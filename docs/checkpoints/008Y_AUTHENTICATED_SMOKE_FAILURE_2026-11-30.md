# 008Y — Authenticated smoke test run (2026-11-30)

## GitHub Actions evidence
- Triggered by isolated feature branch commit `2f04c8557a2be7365585a01c2557df94f3f0c9ca` creating `certification/trigger-008q.txt`.
- Run: https://github.com/andygdz663/aw-owner-control-center/actions/runs/46527788914
- Job ID `142233350835`, `certify`, completed FAILURE.
- Successful steps: checkout, branch confinement, three-environment-secret-presence check. Secrets masked in logs.
- Runner `tools/certify_008q.py` with `AW_008Q_LOAD_SECONDS=0` ran. Reached owner login, returned `{"008Q":"FAIL","reason":"login expected HTTP 200 received 401"}`. Invalid-token negative tests executed earlier in script and did not raise errors.
- Therefore authenticated owner login did NOT pass. No device A/B tests, concurrency or 10-minute load were executed. No tokens or secrets printed.

## Disposable database evidence
- Read restricted `aw_owner_api` role on Neon disposable branch `br-snowy-river-bf60b5j0` database `aw_owner`: `login_limits` owner bucket had `attempts=1` during current 60-second window after the runner. This is strong evidence the deployed API handled the login using the intended disposable database, though full three-role runtime certification is still pending.
- `owner_mfa_state.last_step` was 198 TOTP 30-second steps behind current step, showing that the previous accepted TOTP code was not in the current window; an earlier-step replay lockout is unlikely. It does not identify whether the supplied password or TOTP secret is mismatched.

## Remediation
- Verify Vercel Preview environment effective `AW_OWNER_PASSWORD` and `AW_OWNER_TOTP_SECRET` values correspond exactly to their GitHub encrypted copies; especially avoid mixing Vercel production password and preview password. Do not expose values in chat or logs.
- Verify deployment environment target and source SHA, and retest only with corrected secrets after validating runtime configuration. Never relax authentication or reset TOTP replay state to force a pass.
- No sustained workload, signed-license test, concurrency certification or PITR performed.

**Production release NO-GO.** No default/root Neon branch or coworker systems changed.
