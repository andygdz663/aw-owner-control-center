# 008K Isolated Preview Security Gate

This branch is for the isolated AW Owner Control Center Preview only.
The original main branch remains unchanged.

## Source publication
The owner approved publishing the backend source in this public repository.
Do not commit passwords, connection strings, session tokens, TOTP seeds,
private signing keys, customer information, or live license envelopes.

## Database
Use only Neon branch br-frosty-queen-bfmr2eza, database aw_owner.
Do not target the default staging branch or production.
Use three separate restricted roles:
- aw_owner_api via AW_OWNER_DATABASE_URL
- aw_device_api via AW_DEVICE_DATABASE_URL
- aw_pairing_api via AW_PAIRING_DATABASE_URL

## Deployment blockers
- Review and upload audited backend source on this branch.
- Configure Preview-only AW_OWNER_PASSWORD and AW_OWNER_TOTP_SECRET.
- Verify Vercel Python serverless routing and Preview-only env settings.
- Run authenticated live HTTP integration and authorization tests.
- Test revocation, replay, cross-device isolation, and concurrent enrollment.
- No production deployment until security and recovery certification.
