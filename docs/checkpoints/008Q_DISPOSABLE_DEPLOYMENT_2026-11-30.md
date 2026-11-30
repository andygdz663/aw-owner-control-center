# 008Q — Disposable Vercel deployment (2026-11-30)

## Created and verified
- Separate Vercel project `aw-owner-008q-disposable-certification`, ID `prj_AWSqsK7bkuq5SvXC1BPst3q9Fl4U`; distinct from prior preview project.
- Connected to isolated GitHub branch `feat/008k-isolated-preview`.
- Created encrypted database connection environment variables for `aw_owner_api`, `aw_device_api`, `aw_pairing_api` on the disposable Neon branch `br-snowy-river-bf60b5j0` (`odd-tooth-11945646`, `aw_owner`). The connections were verified to specify the expected restricted roles.
- Created synthetic owner password and TOTP environment variables for the preview target; values are not recorded in this checkpoint.
- Vercel deployment `dpl_GJVhxoUpjJiZY9seiLGXxGhNDZyA`, URL `https://aw-owner-008q-disposable-certification-i1r0iht2p.vercel.app`, target `staging`, reported `READY`.
- Another deployment `dpl_Exoiq3P2RpAM2ABcyysX2VFX3ryd` was unexpectedly classified as target `production` **within this separate disposable Vercel project**. It is not the existing production AW Owner project. It has disposable Neon database connection variables for the production target but lacks owner authentication variables. Do not use it for certification.

## Not yet certified
- `READY` means deployed, not that runtime connectivity and exact environment identity have been proven through HTTP.
- Need verify staging deployment loads the preview-scoped credentials and all three DB URLs, with no production/root Neon connections.
- Need authenticated synthetic A/B HTTP testing, concurrent owner logout and revoked-device tests, ten-minute authenticated load, and supported PITR/restore.
- Remote personal laptop process used for previous tests timed out, so no new HTTP test results are claimed.
- Do not promote any deployment or pair real devices.

**Release decision: NO-GO.**