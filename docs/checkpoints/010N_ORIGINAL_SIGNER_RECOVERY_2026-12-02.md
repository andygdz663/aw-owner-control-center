# 010N — Original Protected Edition signer recovery

2026-12-02. Read-only inspection of the owner's registered work computer. No signing operations or production changes.

- Located original `owner_license_issuer.py` in the Protected v1.0.1 source directory. Source uses `Ed25519PrivateKey`, encrypted PEM loading with an interactive passphrase, sorted compact ASCII JSON canonicalization, UUID license IDs, product `CloserAW.AgentToolkit`, device-specific 64-hex binding and 7/30-day issuance. Output is created exclusively; key generation is a separate command and must not be invoked for renewal.
- Located the original application's `license_public.pem` in the recovered source tree. Decoded SPKI public-key bytes matched the exact committed public key in `api/ed25519_license.py` at the 010M checkpoint. No private key material was read or transferred.
- 010N delivery and extension evidence remains recorded in commit 3afce043f178ac8409a6a92656a99a95a594989f. Original signer source recovery is complete; actual issuance with the existing encrypted private key and independent verification of a new output remain pending. The signer runs locally in the authorized owner environment; the private key and passphrase must never be transmitted to the dashboard or included in repository evidence.
- Source review identified the issuer accepts a company name up to 256 characters, while the cloud verifier accepts at most 200. Use a company label within both limits for testing. Do not modify original source or generate replacement keys.

010O remains gated on successful repeatable issuance; automatic import, signed installer and commercial release certification remain pending.
