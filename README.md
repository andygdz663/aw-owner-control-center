# AW Owner Control Center

Isolated staging implementation for owner-managed applications, registrations and signed license delivery. The commercial V1 platform remains incomplete; existing production deployments and original application packages are preserved.

- [Current checkpoint](docs/checkpoints/013_UNIFIED_DASHBOARD_2026-12-03.md)
- [Feature status, security evidence and production gates](docs/V1-SECURITY-AND-READINESS.md)
- [Owner API and receiver protocol](docs/V1-API.md)
- [Owner operations, deployment and rollback](docs/V1-OPERATIONS.md)

Owner preview: https://aw-owner-control-center-v1-staging.vercel.app

The unified dark, light and mobile dashboard is implemented from the approved image. Authenticated staging navigation, synthetic customer CRUD/export and desktop/mobile layouts are verified. A real 30-day QA request is prepared for owner approval and local Termux signing. The approved QA profile has verified DPAPI enrollment, signed-current-license preflight and original-signature/nonextension acceptance. Fresh owner-local signing and actual new-license activation remain pending. Live billing and customer distribution are disabled.

## Development

Use Python 3.13, create a virtual environment and install `requirements-dev.txt`. Run `python -m pytest`. Database tests require explicit `AW_RUN_STAGING_DB_TESTS=1` and the pinned child configuration; they must never target production. The reported full run includes those tests.

Only the empty `.env.example` belongs in source control. `.env.*.local` configuration, device tokens and signed individual licenses remain private. No original private signing key or passphrase belongs on the server, in this repository or in a release archive.

- [Unified dashboard operation guide](docs/V1-DASHBOARD-OPERATIONS.md)
- UI utility checks: `node --test tests/owner-utils.test.mjs`. Local synthetic interface harness: `python -m tools.ui_fixture_server` (never a deployment acceptance substitute).
