# Unified owner dashboard
The twelve modules share the existing cookie/TOTP session, CSRF protection and aw_v1 staging database. This replaces the earlier read-only inventory page; it does not replace the four original applications.

Use the staging alias, sign in with the separately stored staging owner password and authenticator, then select Command center (dark), Business workspace (light), or Mobile owner. On narrow screens the bottom navigation exposes Overview, Devices, Licenses, Alerts and More. No credentials or API data are stored in browser storage or service-worker caches. The install manifest and service worker provide an installation shell only; offline administrative operation is unavailable.

## Daily operations
1. Devices: inspect registration ID, profile hash, device hash, heartbeat and active-versus-queued expiration. Pair only a profile whose identity output you have verified. The one-time code expires in ten minutes.
2. Licenses: prepare an eligible request, review its exact registration and company, approve and download request metadata. Use the existing issuer in Termux to sign locally. The downloaded metadata is not an executable issuer input or a signed license.
3. Import only the signed artifact. The server verifies its original public key and approved fields. Queue only after a recent receiver preflight. Equal or shorter expiration is rejected; receipt and activation stay separate.
4. Customers: create/edit minimal company/contact/notes records. Associate a customer while preparing requests. History is filtered by the customer's immutable ID. CSV export covers the current page and protects spreadsheet formula cells.
5. Notifications: Check thresholds now evaluates configured expiry/heartbeat limits; acknowledge alerts once reviewed. There is no automatic scheduler or push channel yet.
6. Audit Logs: search by action and export the current page as nonsecret JSON.
7. Settings: save an IANA timezone, comma-separated expiry thresholds and heartbeat timeout. License details include UTC.

## Product integration
Protected Edition: original Ed25519 verifier and real QA profile enrollment/preflight are connected. Import of an original signed QA artifact and downgrade rejection were verified previously. A newly owner-signed, extending license and actual application activation are still required.
Copilot V6.5: independent ECDSA P521 verifier exists; original issuer supports the V1 1/7/30-day formats; a safe receiver and real Windows acceptance still block license preparation.
Vehicle Bridge: separate Ed25519 format; original pinned public key is missing.
CRM Auto-Fill 0.1.4: original entitlement enforcement is not established.

Each product has a separate management page. Disabled installation, update, publication and offline revocation controls are intentional. A receiver registration does not prove application installation. No source archive is replaced.

## Limits
Tables use pages of 50. New-request selectors and product receiver summaries currently inspect the first 50 registrations/customers; use the device table search and open a request from a selected device. Customer history currently shows the most recent 50 linked requests. Subscription administration, signed release publishing, remote app installation and real business metrics are not implemented. Payment view remains unconnected until a separate AW Stripe sandbox is configured; Easy finder billing is untouched.

Session expiry returns to sign-in and clears the rendered owner data. Signing artifacts and one-time pairing codes are held in memory only while their dialogs are open. Downloads are explicit local exports; store them appropriately.

## Current real QA signing request
A 30-day Protected Edition QA request has been prepared and left REQUESTED. Review its exact device/company in Licenses, approve and download the metadata, then sign locally in Termux with the original issuer. Import only the signed output. No license was queued or installed by preparing this request. The current working license remains in place.
