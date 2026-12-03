# 012 — Real QA enrollment, original signature and pending-request safety

Continuation of checkpoint 011. Local date December 2, 2026 (America/Tijuana). **Staging only; commercial platform remains incomplete.**

## Current source and deployment

- Feature branch: `feat/aw-owner-control-center-v1`; runtime commit `54dbc37dcff7fdd32a32b377069d6b1299aba515`. Later evidence/test/helper-only changes do not change the deployed owner runtime.
- Owner deployment: `dpl_5SggJSMgELzDWuzNnLojZeHvcU2m`, READY, target=staging. Alias https://aw-owner-control-center-v1-staging.vercel.app . Existing owner protection retained.
- Device-only deployment: `dpl_J3N4gPoqQoLp3nC8T6wMx42BURqr`, READY, target=staging. Alias https://aw-owner-v1-device-gateway-staging.vercel.app . Restricted source projection, no owner credentials; submitted manifest hash recorded in `../evidence/v1-gateway-source.json`.
- Same isolated Neon child `br-weathered-tree-bfncr6h7`. Migration 013 changes only V1 acknowledgment logic; its ledger checksums prevent accidental reapplication of edited SQL. Original table counts still pass preservation tests.

## Changes and acceptance

- Added manual Windows receiver with an actual Windows token SID hash, pinned gateway origin, DPAPI CurrentUser token storage and profile/hardware/origin checks before decryption. Existing enrollment cannot be overwritten. No signing, owner credentials, application overwrite or startup entry is included.
- Two same-named Desktop Commander registrations came online. Read-only identity checking established the approved `AW-License-QA` profile before any files were staged. A check on the other registration failed its PowerShell safety precheck and ran nothing; it was not used for installation.
- Staged files only under the approved profile's new `%LOCALAPPDATA%/AW-QA-Receiver-V1-011` directory. Reused the existing Python environment. Real DPAPI roundtrip and wrong-context rejection passed.
- Live exact-profile enrollment succeeded; credential remained encrypted in the QA profile. One-time pairing input was consumed and removed. Original-key current-license preflight and empty inbox check passed on both the prior and updated device gateway. No activation was inferred.
- The existing real signed QA artifact was independently verified locally and imported through authenticated staging APIs. Queueing the same expiration returned `DOWNGRADE_REJECTED`. Its test request was superseded without queueing or installation. Hash comparisons verified existing installed bytes were unchanged. Original private signing key/passphrase were never read or requested.
- Added audited expiration for pending signed requests, allowing a new request after an older pending artifact expires. GET history derives effective expiration without replacing historical activation evidence.
- Added explicit supersession of unactivated requests. Signed artifacts and audit history remain immutable. A canceled delivery cannot accept a stale receipt or reset the expiration used to reject a shorter replacement.
- Acknowledgments now lock the device, request and delivery consistently and validate request state before changing receipt/activation records.
- Verified expired-session rejection, persistent limit cutoff/window reset and configured alert deduplication/acknowledgment. No production rate-limit or authentication state was weakened for testing.

Final suite: **73 passed**. Deployed HTTP acceptance: **31 checks passed**. Real QA evidence: `../evidence/v1-windows-qa.json`. No new signing key, original key transfer, live Stripe operation, customer installation, production promotion or changes to original app packages.

## Remaining gates

The exact design HTML is still missing; visual implementation remains on hold as selected by the owner. Separate AW Stripe business account/sandbox is still not connected; Easy finder remains untouched. Real fresh issuance and activation of a later-expiring license require the owner-local Termux step and application acceptance probe. The new V1 receiver remains manual: automatic startup and second-account DPAPI rejection are not certified. Other product trust/issuer contracts and commercial release certification remain open. Initialization artifacts from checkpoint 011 remain recorded in the security report; no new production-labeled builds were created in this continuation.

Resume: supply exact design HTML; prepare/sign a real later-expiring QA renewal locally with the existing Termux issuer; verify receipt, atomic install and actual application acknowledgment; then continue product certification in priority order. Preserve production and stop at approval gates for live billing, customer distribution or irreversible changes.
