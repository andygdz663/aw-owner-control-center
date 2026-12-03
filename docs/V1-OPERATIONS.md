# Owner operations and rollback

## Boundaries

This is a backend staging increment. The exact design HTML was requested before visual implementation; the existing screen is retained with a staging banner, cookie authentication and disabled legacy writes. Three new workspaces, PWA installation and a completed commercial dashboard are not delivered in this increment.

Use the new V1 API only on the dedicated V1 preview. Existing deployments, original application archives and production signing identities remain unchanged. Do not run migration/provisioning scripts against other endpoints.

## Local setup

Create a Python virtual environment and install `requirements-dev.txt`. Run `python -m pytest`. Database tests require `AW_RUN_STAGING_DB_TESTS=1` and the independently pinned child configuration in the gitignored `.env.staging.local`; the tests write explicitly synthetic records on that child. Fixture keys exist only in test memory; public production verification keys are never changed.

The local configuration contains NEW staging owner credentials and database passwords. It is not a deliverable, must remain private and must not be copied to Drive or GitHub. Read the new owner password locally and enroll the new TOTP seed in the owner's authenticator. No original owner credential was retrieved. Existing production login is unaffected. Do not use this staging identity for production.

## Signing and renewal

1. Verify the authorized QA computer, Windows profile and receiver registration independently. Desktop Commander display names alone are insufficient.
2. On the independently verified QA profile, run the V1 Windows receiver's `identity` and `self-test` operations. Prepare pairing for those exact profile/hardware hashes; feed its one-time code to `enroll` via stdin. Its new `enrollment.dpapi.json` contains a DPAPI ciphertext rather than a plaintext token. Do not copy enrollment state between profiles or computers. `receive` rechecks profile, hardware and pinned origin before decrypting.
3. Send a signed-current-license preflight. If current access cannot be established, stop and inspect locally.
4. Create and approve a signing request. The API returns product, company, exact hardware binding and supported duration.
5. On the owner-controlled Termux installation use `$HOME/closer-aw-keys/closer_aw_license_manager.py`. Inspect the existing utility's command help locally; this repository does not guess its command syntax, load its private key or request its passphrase. Do not invoke key generation.
6. Upload only the signed artifact. Import verifies the original pinned public key. Queueing checks freshness and compares expiration with current and previously accepted renewals.
7. Fetch, verify and stage; confirm receipt separately. Apply only to the approved QA profile with backups. Confirm application acceptance through a verified product probe before reporting ACTIVATED.

Protected Edition's cloud verifier accepts 24 hours, seven days and thirty days; request preparation exposes only seven/thirty because recovered original issuer evidence established those durations. Copilot/Vehicle/CRM issuance remains disabled until actual product/issuer capability is established.

Suspending/revoking a V1 receiver blocks further gateway access and delivery. It does not invalidate an already installed offline license. Offline access remains subject to the application's original local verifier and signed expiry.

## Database migration and deployment

The approved child is `br-weathered-tree-bfncr6h7`, project `odd-tooth-11945646`, database `aw_owner`. Migrations `011_owner_v1.sql` and `012_gateway_limits.sql` add only the new namespace and roles. Existing records are not backfilled into enforceable V1 entitlements. `tools/migrate_v1.py` applies 011 only and requires the pinned host in private configuration; 012 must also be applied before serving requests. These are one-time migrations, not idempotent initialization scripts. Increment 013 replaces the V1 acknowledgment function to serialize with owner operations and reject canceled/expired requests. Apply it with `tools/apply_v1_increment.py 013`; a checksum ledger makes repeated application a no-op and rejects changed migration contents. No existing signed artifacts or original tables are deleted.

`tools/provision_v1_roles.py` generates credentials only for the three new V1 roles on the child. Preview configuration uses restricted owner/device/pairing roles, never the migration role. The runtime checks role properties, database name, staging configuration and the database environment marker.

Deploy only tracked/explicitly reviewed source files to the dedicated Vercel project with preview environment variables. Exclude `.env*` except the empty template, virtual environments, test outputs containing secrets and local credentials. Set the exact owner Origin to the new approved preview alias; keep Vercel owner-page protection enabled.

The separate `aw-owner-v1-device-gateway-staging` project serves an explicit device-only source projection from `tools/gateway_source_manifest.py`. It has no owner credential or owner database URL; only restricted pairing/device roles are configured. Its handler rejects owner operations before dispatch. It uses the same V1 database and protocol and does not require Vercel SSO. Cloud synthetic enrollment, preflight, inbox and revocation are verified. Do not give receivers owner SSO credentials or temporary preview access links. Actual approved-profile Windows/DPAPI enrollment and preflight are verified; second-account DPAPI rejection, startup and fresh application activation remain pending.

## Rollback

- Application activation failure: preserve the exception; the helper restores prior bytes atomically and retains its backup. If storage failure prevents automatic restoration, stop the application and restore the verified backup manually. Never overwrite a good license to retry a shorter renewal.
- Application rollback: stop the application, verify the backup's signature/device/expiry, restore it atomically, then confirm application acceptance. Preserve evidence and both artifacts.
- Preview rollback: select the previously tested deployment within this new project; do not touch existing project aliases or production deployment settings.
- Database rollback: disable the new preview or roll back its code. Preserve the additive schema and audit records for investigation; no DROP/TRUNCATE/data-deletion rollback is supplied. Rehearse a new child/restored copy before any future destructive rollback.
- Revoke staging sessions by removing only the affected staging session record through an approved maintenance procedure. Never disclose tokens in reports.

## Remaining owner inputs

The owner approved the image-based dashboard; complete current staging sign-in and owner-local fresh signing for the verified QA profile; create/connect the separate AW Stripe business account and sandbox; establish product-specific source/trust and release approvals. The QA profile is now online and V1 enrollment/preflight is verified; real renewal activation, automatic startup and cross-profile DPAPI rejection under a second Windows account remain unverified. No customer install, live billing or production promotion is authorized by this checkpoint.

## Verified manual QA receiver

V1 files were staged separately under the approved QA profile's `%LOCALAPPDATA%/AW-QA-Receiver-V1-011`. The pre-existing Python environment was reused. Original receiver files, application files and startup configuration were preserved. DPAPI roundtrip/wrong-entropy rejection, live enrollment and signed-current-license preflight passed; the one-time pairing file was removed. There is no new autostart entry. Use the pinned-origin V1 script for manual receive; do not substitute the historical 010P wrapper, which speaks the older protocol.

An existing real signed QA license was imported into staging for signature acceptance and an equal-expiry queue rejection. Its test request was then superseded. This did not issue, queue or install a new license. Fresh issuance still belongs in the owner-controlled Termux environment.

DPAPI uses the individual-user protection mode, no machine-wide flag, and non-interactive operation with origin/profile/hardware context. See Microsoft's [CryptProtectData](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) and [CryptUnprotectData](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptunprotectdata) references. This does not establish resistance to an administrator or compromise of the same logged-in Windows account.
