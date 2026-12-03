# 011 — V1 backend staging checkpoint

Historical checkpoint. Continue from [012 — real QA and expiration](012_V1_REAL_QA_AND_EXPIRATION_2026-12-02.md), which records the reconnected QA profile, new receiver acceptance and updated deployments.

Local date December 2, 2026 (America/Tijuana). Protocol: initialize/resume/audit completed; reversible isolated implementation authorized; implementation and test completed for the backend subset below; handoff blocked for remaining UI/product/business acceptance. **Commercial platform remains incomplete.**

## Source and environments

- Repository: `andygdz663/aw-owner-control-center`; feature branch `feat/aw-owner-control-center-v1`.
- Base: `2f149bceed7d98e3ca467294c8c43f23f89eba1e`. Implemented core commit `dbc27b781907d1890c3a1d709da3cab0f77dd5a2`; Vercel discovery fix `af2d6458f5ac7d6bae8f13d7ad9753b1ec71d26c`; owner/gateway namespace fix `52812ca47af29d5a9c9a7d2f4e3f270843550e3e`; final deployed runtime `4ed4411bf300600ca758d8aba9f22d82e0118af1` adds input-validation hardening. Subsequent evidence-only commits do not change the deployed owner runtime.
- Verified owner deployment `dpl_4UGxppoutopHb3hxJJp9JgFJJGmR`, target=staging, READY. Stable new alias: https://aw-owner-control-center-v1-staging.vercel.app . Existing Vercel owner-page protection retained.
- Verified device-only deployment `dpl_7iGkS3Gyoh5JXSwDkSCDWYhUfwZn`, target=staging, READY. New alias: https://aw-owner-v1-device-gateway-staging.vercel.app . Source projection produced by `tools/gateway_source_manifest.py`; no owner secrets/owner database URL deployed there.
- Neon child `br-weathered-tree-bfncr6h7`, parent `br-wandering-grass-bf2msomx`, project `odd-tooth-11945646`, database `aw_owner`; new schema `aw_v1`, three new restricted roles and preview-only credentials. Parent branch untouched.
- Terminal Git push was denied because its configured identity was `andygdz93-dev`. Publication used the authorized GitHub connector; local source tree matched the remotely created core tree.

## Acceptance evidence

25 baseline tests passed; final suite 60 passed. Thirty-one protected-owner/device-gateway deployed HTTP checks passed. Tests include original/synthetic license formats, duplicate enrollment, identity/role denial, MFA replay, CSRF, cookie/logout behavior, signing approval/import, downgrade protection, idempotent delivery, receipt versus activation, nonce replay/conflict checks, receiver access suspension/revocation, atomic rollback and Stripe fixtures. Synthetic records on the new child are explicitly labeled; no customer device was enrolled or installed.

Original child table counts remained 20 devices, nine deliveries, four bindings and two administrative lifecycle rows. Signature keys were synthetic in tests; no original private signing key or passphrase was accessed. Desktop/mobile screenshots show the retained login page; mobile width 390 has no horizontal overflow.

All feature dispositions and production gates are recorded in `../V1-SECURITY-AND-READINESS.md`; API contracts in `../V1-API.md`; owner operation/deployment/rollback instructions in `../V1-OPERATIONS.md`. Empty environment template is `.env.example`. Private staging access instructions remain only in the ignored local `.env.owner-access.local`; do not publish it.

## Corrections and unresolved blockers

Deployed verification found/fixed Python handler discovery and an owner-registration route colliding with the device namespace. Initial production-labeled artifacts in the two new staging-only projects are recorded in the security report; they received no preview credentials, and new aliases now point to staging builds. Existing production projects, aliases, packages, signing identities, Easy finder and original records were not changed.

The exact design HTML remains missing; the user explicitly chose to wait for it. No new unified dashboard/PWA is claimed. The approved `DESKTOP-HBQRG1H` QA registrations were reported offline, so no V1 installation or real activation was attempted. Separate AW Stripe account onboarding/connection remains pending; live billing disabled. Copilot capability, Vehicle Bridge trust anchor, original CRM enforcement and signed release certification require product evidence. Real Termux issuance and application-loaded acknowledgment remain unverified.

Next work: obtain the exact visual file and approved QA connection; implement shared workspaces against these APIs; certify V1 DPAPI and the Protected Edition application probe, then fresh original-key issuance; continue product validation in required order; connect separate AW sandbox and complete billing adapters. Stop before production/live billing/customer distribution until explicitly approved.
