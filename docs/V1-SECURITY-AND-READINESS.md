# V1 security verification and production readiness

Updated December 3, 2026 — America/Tijuana. Overall disposition: **NOT READY FOR PRODUCTION**.

## Evidence

- Baseline: 25 existing tests passed before implementation.
- Final automated run: 77 Python tests plus four frontend utility checks passed, including pinned isolated PostgreSQL, actual HTTP authentication, synthetic crypto, transactional lifecycle, Stripe fixtures, local atomic rollback and device-only route tests. `evidence/v1-tests.xml` is the machine-readable result.
- Historical deployed acceptance before the current UI/authentication changes: 31 HTTP checks passed across the protected owner preview and separate device gateway; status-only evidence is in `evidence/v1-preview-smoke.json`.
- Original table counts on the child remained devices=20, deliveries=9, bindings=4, administrative lifecycle licenses=2. No updates/deletes were issued against these original data tables. These checks establish counts, not a full content-hash comparison.
- New owner/device/pairing roles passed identity/property checks and were denied deletion of original devices. Runtime rejects mismatched role and environment marker.
- Signed test fixtures use newly generated in-memory synthetic keys. Original Ed25519 public bytes are unchanged. No original private key or passphrase was accessed.
- Active frontend contains no sessionStorage/localStorage/bearer credential storage. Cookie flags, MFA replay rejection, wrong Origin, missing CSRF, invalid session and post-logout rejection were verified.
- Reviewed source scan found no known local staging secrets or private-key PEM material. This is a targeted scan, not a complete historical repository or independent penetration audit.
- New unified dashboard captured at desktop and 390px mobile widths using explicitly labelled synthetic fixtures. Local fixture checks include approval metadata and invalid import feedback. Additional screenshots and CRUD/export/settings/navigation were verified on authenticated staging. Physical Android installation is not certified.

## Feature disposition

VERIFIED means the named behavior has the evidence above; it does not mean the entire product is certified.

| Feature | Status | Boundary |
|---|---|---|
| Existing repository/branch/deployment/schema audit | VERIFIED | Current implementation base and prior prototype mapped |
| Isolated feature branch, new database child and restricted roles | VERIFIED | Existing production targets and original records preserved |
| Additive migrations | VERIFIED | Applied on child; role-denial and original-count checks passed |
| Database content-hash preservation / restore rehearsal | NOT IMPLEMENTED | Counts only; rollback uses code disablement and retained additive data |
| Password/TOTP login, MFA replay protection | VERIFIED | New staging identity; original authentication unchanged elsewhere |
| HTTP-only cookies, CSRF, logout locking | VERIFIED | Cookie flags, guards and post-logout denial tested |
| Session expiration | VERIFIED | An expired session was rejected at the actual HTTP boundary; no clock changes or auth weakening |
| Login and device rate limiting | VERIFIED | Persistent cutoff and login-window reset tested on isolated buckets; throughput/stress acceptance remains unverified |
| Server authorization, parameterized SQL, restricted roles | VERIFIED | Functional positive/negative tests; no penetration-audit claim |
| New device enrollment and exact-profile binding | VERIFIED | Synthetic local/HTTP/cloud; no silent hardware/profile reassignment |
| Windows profile SID derivation and DPAPI integration for V1 | VERIFIED | Actual token SID, DPAPI roundtrip, wrong-context rejection, live pairing and decryption tested on approved QA account; second-account decryption test pending |
| Heartbeat/preflight and online/offline/unknown API states | VERIFIED | Real QA signed-current-license preflight and synthetic no-license cases; receiver remains manual |
| Device suspension/reactivation/revocation | VERIFIED | Gateway delivery/access enforcement only |
| Instant revocation of installed offline licenses | NOT IMPLEMENTED | Original offline expiry policy remains |
| Owner signing requests and approval/rejection | VERIFIED | Protected 7/30-day requests only |
| Termux original-key fresh issuance | BLOCKED | No owner signing performed in this run |
| Independent original-format verification | VERIFIED | Actual QA artifact verified locally and by deployed import against original pinned key; no private key accessed |
| Signed import, request matching and idempotent queueing | VERIFIED | Synthetic-key acceptance through actual isolated database |
| Receipt separate from activation | VERIFIED | Fetch/receipt do not imply activation; nonce/hash/terminal outcome checks |
| Real Windows application activation confirmation | BLOCKED | Actual application probe/QA acceptance unavailable |
| Expired pending requests and supersession | VERIFIED | Audited expiration releases renewal slot; stale acknowledgments rejected; supersession preserves accepted-expiration limit |
| Real existing-artifact nonextension protection | VERIFIED | Existing original-key QA license imported, equal-expiry queue rejected, request superseded; installed bytes unchanged |
| Active-vs-queued API and nondecreasing access watermark | VERIFIED | Shorter/equal renewal rejected; longer renewal accepted |
| Atomic file install, durable backup and rollback | VERIFIED | Local Windows filesystem with synthetic licenses and injected failures |
| Actual application crash/restart recovery | BLOCKED | Original application's acceptance probe not integrated |
| Receiver receipt transport | VERIFIED | Durable staging test and no implicit activation |
| Automated Windows startup/install distribution | NOT IMPLEMENTED | Existing originals preserved; no customer/work installation |
| Four-product capability registry and priority order | VERIFIED | Unsupported capabilities explicitly blocked |
| Copilot complete issuer/receiver lifecycle | BLOCKED | Original issuer durations and public key confirmed; safe receiver and actual Windows application acceptance pending |
| Vehicle Bridge complete licensing | BLOCKED | Existing trust anchor not provisioned |
| Original CRM 0.1.4 entitlement enforcement | BLOCKED | No verifier contract established; no substituted product format |
| Customer create/update/search/pagination APIs | VERIFIED | Synthetic database/HTTP acceptance |
| Customer UI and subscription/payment connection states | VERIFIED | Authenticated deployed customer create/search/edit/CSV export and unavailable billing screens observed; no subscription administration claim |
| Stripe webhook signature/test-mode guard and deduplication | VERIFIED | Synthetic raw signed events; Easy finder explicitly rejected |
| Read-only invoice reconciliation | VERIFIED | Fixture SDK reads plus actual database persistence/deduplication |
| Separate AW Stripe business account/sandbox connection | BLOCKED | Owner onboarding/connection not completed |
| Subscription/refund/dispute adapters and product price mapping | NOT IMPLEMENTED | Unsupported event types return explicit adapter-required errors |
| Automatic paid-renewal signing request creation | NOT IMPLEMENTED | No account/catalog mapping; payment never grants access |
| MRR, CLV, trial conversions and product performance | NOT IMPLEMENTED | API exposes unavailable values, no invented commercial metrics |
| Notification deduplication and acknowledgment | VERIFIED | Signing/signature/downgrade alerts tested |
| Configurable threshold evaluation | VERIFIED | Configured heartbeat/expiration thresholds, deduplication and acknowledgment rechecks tested; scheduling remains manual |
| Integrity telemetry and release certification | NOT IMPLEMENTED | Integrity unknown; release publication disabled |
| Signed update distribution and release rollback orchestration | BLOCKED | Approved manifest trust and product packages required |
| Audit events and paginated nonsecret report | VERIFIED | Explicit transition/security rejection records and authenticated read API |
| Complete audit coverage / immutable external audit sink | NOT IMPLEMENTED | Direct maintenance edits and every failed gateway request are not captured |
| Dark/light/mobile unified workspaces and twelve-module UI | VERIFIED | All twelve modules navigated in a local synthetic browser; this does not establish deployed authenticated acceptance |
| PWA manifest and cache-free installation worker | IMPLEMENTED BUT UNTESTED | Install affordance observed locally; physical Android installation not verified; no offline admin support or API cache |
| Mobile approval/countdown/paste import UI | VERIFIED | Local synthetic approval and invalid JSON feedback; countdown boundary tests; original signed acceptance remains separate backend evidence |
| Authenticated deployed dashboard acceptance | VERIFIED | Existing valid owner session: twelve modules, four product pages, synthetic customer CRUD/export, same-value settings save and mobile QA device countdown/navigation; fresh original-key activation remains a separate gate |
| Staging deployments and environment banner | VERIFIED | Owner preview and device gateway target=staging, HTTP acceptance passed |
| Desktop/mobile sign-in screenshots | VERIFIED | Retained screen only, not new workspace acceptance |
| Production release / live billing / customer delivery | BLOCKED | Separate approval and remaining acceptance required |

## Deployment incident and residual artifacts

The first owner deployment omitted an explicit target and Vercel labeled it production inside the newly created staging-only project. The first gateway request explicitly specified staging but Vercel likewise labeled its initial build production. Cancellation requests arrived after both completed. Their runtime database/owner credentials were preview-only and were absent from those builds. No existing production project/domain was targeted and no preview was promoted.

Subsequent builds explicitly report target=staging; the new project aliases were reassigned to those builds. The two initial production-labeled initialization artifacts remain in the new projects under immutable URLs, without application credentials. They were not deleted through a destructive cleanup workflow. This is a recorded deployment-policy deviation; do not treat it as a production release or omit it from approval review.

## Production approval checklist

- [x] Implement the image-based dark/light/mobile workspace and twelve modules as newly approved.
- [x] Verify authenticated staging navigation, customer CRUD/export and desktop/mobile views with an existing owner session.
- [x] Confirm authorized device/profile identity and verify V1 DPAPI, enrollment and signed-current-license preflight.
- [ ] Certify V1 startup, second-profile DPAPI rejection and actual application acceptance probe.
- [ ] Demonstrate fresh owner-local issuance with original Termux key and real receipt/activation, without transferring private material.
- [ ] Validate all four products in priority order; establish missing verifier/trust/issuer contracts.
- [ ] Certify signed manifests, installer/update signatures, clean install, upgrade and real application rollback.
- [ ] Connect separate AW Stripe sandbox; map catalog; implement outstanding adapters and renewal requests; reconcile failure/refund/dispute/cancellation scenarios.
- [ ] Verify actual commercial metrics and approve business policy, terms and customer delivery.
- [ ] Complete security/load/concurrency assessment, audit coverage, recovery drill, migration content comparison and monitoring.
- [ ] Resolve/archive initialization deployment artifacts under owner-approved cleanup policy.
- [ ] Obtain explicit owner approval for production promotion and separately for live billing/customer installations.

## Continued QA evidence

The previously unavailable approved QA profile reconnected. Identity was independently confirmed before staging a separate V1 receiver directory. Its existing Python environment was reused; original receivers, application, license and startup configuration were preserved. The real gateway accepted exact-profile enrollment and a current-license preflight with original-key verification. Token storage was DPAPI ciphertext only; the one-time pairing file was removed. Hash comparisons before and after the real artifact test confirmed the installed license was unchanged. No new artifact was queued or activated. See `evidence/v1-windows-qa.json`.

Increment 013 was applied only to the pinned child and recorded with a checksum; an unchanged retry was a no-op. Owner and gateway were redeployed with explicit staging targets. Fresh signing, actual renewal activation, unified UI and separate AW Stripe onboarding remain required. The exact design file is still absent and the only connected Stripe account remains Easy finder, which was not changed.

## Checkpoint 013 scope

The earlier design hold was explicitly superseded by owner approval. See `V1-DASHBOARD-OPERATIONS.md`, `checkpoints/013_UNIFIED_DASHBOARD_2026-12-03.md`, `evidence/v1-dashboard-browser.json` and `evidence/v1-product-source-audit.json`. Copilot original public-key/field compatibility and the original issuer range are confirmed; synthetic 1/7/30-day adapter tests pass. Its complete delivery lifecycle stays BLOCKED until receiver/application acceptance. Application installation, release certification, subscription administration and business metrics remain NOT IMPLEMENTED. Customer account status does not independently suspend installed offline entitlements. Exports cover the current page only. No new migration or production promotion occurred in checkpoint 013.
