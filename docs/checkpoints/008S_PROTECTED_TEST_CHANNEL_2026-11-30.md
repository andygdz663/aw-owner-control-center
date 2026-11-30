# 008S — Protected test channel verification (2026-11-30)

## Evidence
- New disposable Vercel project `prj_AWSqsK7bkuq5SvXC1BPst3q9Fl4U` remains SSO protected (`all_except_custom_domains`).
- Generated temporary Vercel Deployment Protection automation bypass secret and sent `x-vercel-protection-bypass` header from authorized personal laptop to the protected deployment `dpl_GJVhxoUpjJiZY9seiLGXxGhNDZyA`.
- Protected request to GET `/api?op=devices` with no application bearer responded **HTTP 401, Content-Type application/json**, consistent with the application API rejecting an unauthorized call rather than Vercel's HTML SSO interception.
- Temporary bypass used for that request revoked promptly after the test.
- Two additional test bypasses created while investigating were revoked. One preexisting/first bypass is required by Vercel as the `VERCEL_AUTOMATION_BYPASS_SECRET` environment variable; attempts to revoke it return HTTP 400, 'One bypass must be the VERCEL_AUTOMATION_BYPASS_SECRET Environment Variable set on deployments.' No bypass secret values are stored here.
- A temporary disposable owner session was created on the disposable Neon branch `br-snowy-river-bf60b5j0` and subsequently deleted. No successful authenticated HTTP owner test was obtained.

## Limits and next work
- The **protection bypass channel** was shown to reach JSON API; full authenticated API channel remains **uncertified**. An attempted remote invocation carrying bearer credentials was blocked by tool security checks. Do not work around the security check by logging tokens or weakening project protection.
- For completed certification, use an approved secret-handling mechanism (e.g., deploy-only ephemeral test runner with scoped secrets) that never exposes tokens in logs or commands. Then run A/B isolation, session race, 10-minute authenticated load, and supported isolated recovery.
- Initial 401 results without bypass do not demonstrate API denial; they may be Vercel SSO.

**Release: NO-GO. No existing production branch or coworker devices changed.**