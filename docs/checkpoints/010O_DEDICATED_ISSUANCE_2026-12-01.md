# 010O — Dedicated signing architecture authorized and staged
Owner authorized a separate Vehicle Bridge Ed25519 signing authority, reusing existing licensing infrastructure. Do not reuse Closer AW Protected private key.
Created owner-side bridge_signer.py in isolated staging ZIP and staging/vehicle-bridge/bridge_signer.py; canonical signed envelope product CloserAW.VehicleBridge, device hash, UUID, 1/7/30 day durations.
Local reproducible test: python -m unittest -q test_license_gate test_license_runtime test_license_import test_bridge_signer → 22 tests passed; synthetic ephemeral keys only.
Archive: CloserAW-VehicleBridge-010O-Issuance-Staging.zip, SHA256 393ef9bc1427cfe4738773f0567d703243cb7a737426c86e8fd15a40c993653f.
No private key generated/provisioned on owner laptop: attempted remote Node inline command failed with syntax error, so do not claim key creation. No private signing key committed, no real license issued. No Owner Control Center issuance/delivery backend changes; no public key pinned. App remains fail-closed. Windows GUI, renewal, revocation, real delivery remain untested. Not deployable.
Next: securely generate and protect private key on owner laptop, obtain only public key, pin it, add issuance integration to existing owner workflow, verify end-to-end in staging. Preserve Protected and Copilot. No production changes.
