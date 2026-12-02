# 010O signed import staging implementation
Date 2026-12-01 local. Isolated archive: CloserAW-VehicleBridge-010O-Import-Staging.zip SHA256 0c876319ec5f8fd2db197b7709e43138acf208a7735f9fe9cbdee28156a539b8.
Based on 010O enforcement archive. Added license_import.py and six tests; original files preserved.
Local command: python -m unittest -q test_license_gate test_license_runtime test_license_import → 19 tests passed. Python py_compile of gate/runtime/import/popup → exit 0. Linux, ephemeral keys, mocked UI. Archive contains exact test_license_import.py.
Importer verifies already-signed Vehicle Bridge product/device/Ed25519/expiry and atomically replaces license.json; invalid import preserves previous file.
BLOCKED: no approved Vehicle Bridge signer/public key provisioned, no end-to-end owner delivery, real Windows activation, revocation/renewal policy, or GUI regression. Runtime intentionally fails closed. Not deployable, not commercially certified. No production or customer changes. Preserve Protected and Copilot.
