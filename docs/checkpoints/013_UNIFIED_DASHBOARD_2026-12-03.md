# 013 — Unified owner dashboard and product adapter audit
December 3, 2026. Staging only. Continues checkpoint 012.

The owner explicitly approved implementing the dashboard from the supplied image, superseding the earlier wait for exact design HTML. The existing Python/Vercel/Neon architecture and original application packages were retained.

## Implementation
- Twelve-module dashboard with dark command view, light business view and responsive mobile owner controls/bottom navigation.
- Existing cookie/TOTP/CSRF APIs connected for V1 devices, pairing, registration status, request preparation/approval/rejection/supersession, signed JSON import, queueing, customers, alert acknowledgment/evaluation, audit export and timezone settings.
- Active and queued licenses are separate. Countdown uses owner timezone and license detail includes UTC. Profile/registration hashes distinguish shared hardware; installation and integrity stay unknown.
- Product pages preserve required priority and separate schemes. Unsupported application installation, update delivery, remote offline revocation and release publication remain disabled.
- Customer history is filtered by immutable customer ID. Device and request searches now include IDs/bindings. Connection status uses the configured heartbeat threshold.
- Spreadsheet export escapes formula cells. Untrusted values are HTML-escaped. Session expiry clears owner DOM and transient dialogs; no browser credential storage.
- PWA manifest/install shell added. Service worker has no cache storage and no fetch interception. Physical Android installation is unverified; offline admin operation is unavailable.
- Original Copilot Windows source was inspected read-only. Its P521 public key matches the pinned DER. V1 company mapping now reads the signed `customer` field. Strict customer validation belongs to V1; the older verifier contract is preserved. Copilot's current import overwrites before validation, so an isolated safe receiver/probe is still required.

## Acceptance
- Full Python suite: **77 passed**, including isolated real database, HTTP security, synthetic license lifecycle and rollback.
- Frontend utilities: **4 passed** (HTML escaping, CSV injection defense, countdown boundaries and downgrade explanation).
- Strengthened customer isolation test: positive linked records for two distinct IDs, negative cross-customer query and parameterized search; fixture transaction rolled back.
- Authenticated deployed acceptance: all twelve modules/four product pages, synthetic customer CRUD/export, same-value settings save, real QA request preparation and mobile countdown/navigation passed. Final Copilot 1/7/30 compatibility and disabled preparation were rechecked after the last runtime deployment.
- Local synthetic browser harness: all twelve modules, desktop dark and light views, customer edit/save, signing approval metadata download, invalid JSON error, settings save, notification acknowledgment, separate blocked Copilot controls, mobile cards/countdown and accessible drawer. No browser console errors observed.
- 390px viewport: no horizontal overflow. Desktop, business and mobile screenshots are explicitly labelled synthetic fixture evidence.
- Source scan: no known staging secrets/private keys and no active frontend bearer/browser credential storage.
- Runtime source: `cb53f68c3b87ca3fdcd852410137762ea92f971d`; feature branch `feat/aw-owner-control-center-v1`.
- Requested deployment: `dpl_3UnGqa8oJhTPZLg5UbR7UAyMF2WM`, explicit target staging. READY was verified; the staging alias points to this deployment. Seven deployed asset hashes match reviewed source; five unauthenticated owner API reads return 401 with no-store. Evidence: `../evidence/v1-dashboard-deployment.json`.

## Authenticated preview acceptance
The saved local QA password/TOTP no longer matches the deployed owner configuration. Current credentials were not read, reset or overwritten, and protections were not weakened. An existing authenticated owner browser session subsequently became available. All twelve deployed modules and four product pages loaded. A clearly synthetic customer was created, searched, edited to closed, persisted and exported; the downloaded CSV was verified. Customer-specific empty history and settings save with unchanged values passed. The mobile real QA device search returned one card, showing active expiration separately from no queued artifact. The 390px mobile document did not overflow and drawer navigation passed.

A real Protected QA 30-day request is now REQUESTED for owner review. It was not approved, signed, queued or installed. Private request metadata is stored locally in an ignored file, not in source or the archive. No actual QA company, license ID or signed envelope was added to public evidence. The original Termux key remains untouched.

## Product gates and next work
1. Protected Edition: original signature and actual QA receiver enrollment/preflight/downgrade evidence from checkpoint 012 retained. Fresh extending issuance must occur in owner Termux, then real application receipt/activation acceptance.
2. Copilot: field/public-key compatibility confirmed; original issuer range and compatible 1/7/30-day formats confirmed; safe receiver and Windows application acceptance still block delivery.
3. Vehicle Bridge: original separate trust anchor is still missing.
4. CRM 0.1.4: original entitlement enforcement is not established.
Separate AW Stripe sandbox is unconnected. Live billing, subscriptions/refunds/disputes, certified update distribution, automatic startup, push alerts and production promotion remain blocked or not implemented as detailed in the status report.

No new database migration was required. Existing additive migrations 011–013 and the verified isolated child remain. Existing original data counts passed; no production records or original app packages were changed. Deployment/rollback, API documentation, environment template and owner manual remain in this repository.

Resume with owner review/approval and original-key local signing of the prepared Protected QA request, then complete real receipt and application activation. Complete the original-key Protected renewal before enabling the next product's delivery capability. Production promotion, live billing and customer installation still require separate approval.

Final UI polish: short desktop sidebar scroll/collapse/expand and collapsed link labels were verified in the local fixture; final cloud identity and targeted acceptance are recorded in deployment/browser evidence. Pairing UI expiration now clears only its own displayed code; the full visual timer was not waited out.
Final authenticated cloud recheck confirmed sidebar collapse and expansion after the short-window fix, with owner settings preserved.
