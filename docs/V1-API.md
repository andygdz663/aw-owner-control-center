# V1 staging API

All calls use `/api?op=OPERATION`. JSON only; maximum request body 16 KiB, signed envelope 8 KiB. Responses have `Cache-Control: no-store, private`. Errors are `{ "error": "STABLE_CODE" }` with HTTP 400/401/403/404/405/409/413/429/503. No private signing operations exist.

## Authentication

POST `login`: `{password, otp}`. Requires exact configured HTTPS `Origin`. Returns `{ok, csrf, expires_in:1800}` and a Secure/HttpOnly/SameSite=Strict `__Host-aw_owner` cookie. No bearer session token is returned. GET `session` restores the CSRF token for the authenticated browser. Every owner POST requires `X-CSRF-Token`, JSON Content-Type and exact Origin. POST `logout` invalidates the server record under an exclusive session lock. Owner credential and TOTP replay failures are generic. Global login cap is ten attempts/minute.

New preview sessions are stored in `aw_v1`; copied legacy sessions are never accepted. Device tokens cannot authorize owner operations. Legacy `devices` is an authenticated, read-only inventory compatibility operation; legacy writes return 409.

## Owner operations

Prefix operations below with `v1-`. Lists use GET, writes POST. Paginated lists return at most 50 records; `offset` is 0–100000, `search` at most 200 characters. UUIDs are required where IDs are documented.

| Operation | Input / behavior |
|---|---|
| products | Capability registry in required priority order; unavailable durations are empty |
| overview | Staging indicator and database counts; business metrics unavailable |
| devices | V1 registrations, profile hashes, current verified license ID/expiry and queued artifact; integrity unknown |
| pair | `{product:"protected", profile_hash, device_code, label}`; one-use ten-minute code, exact expected profile/hardware binding |
| registration-status | `{id,status:"active"|"suspended"|"revoked"}`; revoked registrations require separate review rather than silent reassignment |
| request | `{device_id,product,company,days,idempotency_key,customer_id?}`; Protected 7/30 days only; identical retries return original request |
| requests | Request/artifact/delivery history; RECEIVED and ACTIVATED remain separate |
| approve | `{id}`; returns signing request metadata and existing Termux issuer location |
| reject | `{id}`; only unsigned REQUESTED/APPROVED requests |
| supersede | `{id,reason}`; closes an unactivated request and removes it from delivery; preserves artifact, audit and all accepted-delivery expiration records; installed offline access is unchanged |
| import | `{id,envelope}`; owner approval required, pinned original signature verified, company/duration/device/product matched |
| queue | `{id}`; verified unexpired artifact, active receiver and preflight within five minutes required; rejects shorter/equal renewal |
| customers | Searchable, paginated customer records |
| customer-save | `{id?,company,contact?,notes?,status?}`; limited strings, account status active/suspended/closed |
| audit / export-audit | Paginated JSON audit report; no envelopes, credentials or customer contact/notes logged |
| notifications | Deduplicated owner alerts |
| acknowledge | `{id:<integer>}`; acknowledges notification |
| settings | Timezone and alert thresholds |
| settings-save | `{timezone,expiration_days:[7,3,1,0],heartbeat_seconds:90}`; IANA timezone, thresholds 0–90 days, heartbeat 60–86400 seconds |
| evaluate-alerts | Explicitly evaluates heartbeat and expiration thresholds; no scheduler claimed |
| payments | Unconnected until separate AW sandbox configuration exists; no invented MRR/CLV |
| stripe-reconcile | `{event_id}`; reads verified current Stripe invoice, never grants access or creates charges |
| releases | Read-only release inventory; publication disabled pending signed certification |

## Receiver protocol

POST operations `v1-device-enroll`, `v1-device-preflight`, `v1-device-inbox`, `v1-device-receipt`, `v1-device-activation`. Enrollment uses the pairing DB role; the other operations use the device DB role with `Authorization: Bearer <device token>`. Credentials are hashed at rest. Gateway requests have fixed persistent global limits (20 enrollments or 600 device operations/minute).

1. Enroll with `{code,profile_hash,device_code}`; returns `{id,token}` once. Windows profile hash must be calculated from the authorized profile identity and checked before installation. DPAPI storage integration for this new protocol is pending; never put tokens in arguments, URLs or ordinary logs.
2. Preflight with `{active_envelope,app_version}` or `{active_envelope:null,active_state:"none",app_version}`. Existing signed expiration establishes a nondecreasing watermark, including an expired historical license. An unreadable current artifact is not equivalent to no license.
3. Inbox returns delivery IDs, per-delivery nonce, exact envelope hash, request ID and envelope. Fetch alone changes no lifecycle state.
4. Independently verify and durably stage the artifact, then receipt `{delivery_id,nonce,hash}`. Receipt changes only to RECEIVED.
5. After atomic installation and an actual product check, activation requires `{delivery_id,nonce,hash,outcome:"ACTIVATED",active_envelope,application_observation:{license_loaded:true,product:"CloserAW.AgentToolkit",license_id}}`. Failed activation reports `outcome:"FAILED"`. A receipt must exist first. Wrong identity/nonce/hash and conflicting terminal outcomes are rejected. Trusted receiver acknowledgments are evidence, not independent application attestation; the real application probe remains a Windows acceptance gate.

`tools/v1_receiver.py` stages and acknowledges receipt only. It never fabricates application confirmation. `tools/v1_windows_receiver.py` derives the Windows token SID hash, pins the approved staging gateway, stores tokens using DPAPI CurrentUser with origin/profile/hardware context, and revalidates the binding before decrypting. `identity`, `self-test`, `enroll` and `receive` are manual operations; enrollment reads its one-time code from stdin. Enrollment refuses to overwrite an existing state file. No owner credentials or signing keys are accepted.

`tools/activate_protected_010p.py` supports an injected application-confirmation callback, durable backups and rollback; its default result describes installation on disk, not dashboard activation.

Pending signed requests expire with an audit event when a replacement request is created or `evaluate-alerts` runs. Reads expose a derived `effective_state` for expired artifacts without changing historical activation evidence. Requests canceled as SUPERSEDED reject stale receiver acknowledgments. Canceling a delivery never resets the expiration used for downgrade checks. No automatic notification scheduler or remote offline-license revocation is implied.

## Stripe boundary

POST `stripe-webhook` verifies Stripe's signature over the exact raw body and rejects live events. It is disabled without a separate AW account, `rk_test_` restricted key and endpoint secret. Easy finder's existing account is explicitly rejected. Valid events enter PENDING_RECONCILIATION; duplicates are idempotent. Reconciliation verifies account identity, retrieves the event and current invoice through StripeClient GET methods and stores minimal fields. Unsupported event adapters, subscription synchronization and invoice-to-product signing-request mapping remain blocked. No live billing, subscription creation, cancellation, refund, tax or payout APIs are called.

## Dashboard query additions (checkpoint 013)

Device search covers label, registration UUID, product and profile/device hashes. Request search covers company, request UUID, registration UUID, product and signed license ID. Requests accept an optional `customer_id` UUID filter applied server-side before pagination; wrong customer IDs do not reveal other customers' requests. Device connection status uses the saved heartbeat threshold. These reads retain owner session authorization and parameterized SQL.
