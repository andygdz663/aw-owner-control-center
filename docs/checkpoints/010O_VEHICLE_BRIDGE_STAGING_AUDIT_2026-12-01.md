# 010O — Vehicle Bridge staged licensing audit
Date: 2026-12-01 local. Documentation only; original apps and production untouched.

## Input artifact
CloserAW-VehicleBridge-010O-Enforcement.zip (conversation attachment), SHA256 8228925fd91064112d5a2fda5c5d980603582529d3441c4f723ee6a1ba928de4.
Compared archive contents with Closer_AW pop up.zip: existing staging popup, vehicle capture and bridge; 010O adds license_gate.py, license_runtime.py, test_license_gate.py, test_license_runtime.py, startup integration in closer_aw_popup.py.
The archive README explicitly says not deployable and no trusted public key pinned.

## Reproduced tests
Extracted archive to isolated working directory. Ran `python -m unittest -v test_license_gate test_license_runtime` in Closer_AW_Vehicle_Bridge_STAGING: 13/13 passed (0.024s).
Ran `python -m py_compile license_gate.py license_runtime.py closer_aw_popup.py`: exit 0.
Tests use ephemeral keys and mocked Tk UI, not live Windows machine identity, real owner-signed licenses, backend delivery, or end-to-end VICIdial workflow.

## Findings
License gate validates product CloserAW.VehicleBridge, signed Ed25519 payload, device code, issued/expiry times and 1/7/30-day durations. Runtime gate blocks popup startup and capture server until license passes, periodically rechecks, and shuts capture server down on normal exit.
CRITICAL: license_runtime.TRUSTED_PUBLIC_KEY=None, so all real startup attempts fail closed. Device hash uses Windows MachineGuid; product-scoped hashing is not hardware attestation. No approved production public key or Vehicle Bridge issuance/delivery integration verified. Offline verification cannot immediately enforce server revocation and can be vulnerable to clock rollback. Browser helper integration and real Windows GUI not tested. Do not distribute this archive as licensed app.

## Decision and next action
Reuse this tested staging implementation; do not rewrite it or alter Protected/Copilot. Before commercial completion: obtain approved public verifier key and signing/delivery compatibility, validate actual Windows device binding, add renewal/revocation policy and tests, run real UI + vehicle-capture regression, then package and certify. No production promotion without separate approval.
