# 010N — Protected Edition renewal acceptance

Date: 2026-12-02 (Tijuana). Scope: owner's personal laptop, isolated staging, no production promotion.

## Evidence
- Existing valid license ID c89d3d0a-16f1-45b9-8ec4-977621013c88, expiration 2026-12-08T00:31:09Z.
- A previously generated signed renewal from the owner's Library, ID f489ab79-e007-4268-89a6-b690dc0b8763, was independently verified against the committed Ed25519 public key. New expiration 2026-12-09T06:49:28Z; extension 30h18m19s. Original file SHA256 f1089c8a0f4d8ba6ad87bb8cfa50fd4315d71bb11c460e31ab0338829df1c71d.
- Owner queued renewal through authenticated signed-delivery lab on staging deployment pinned to commit 421f7e8f77719fb23f5a751a298dff5edfe3d799. Read-only Neon query confirmed isolated branch, unrevoked registered laptop, matching binding, envelope ID and expiry.
- Laptop retrieved inbox file; remote read confirmed matching ID and expiry. Received SHA256 5795337725c74e05a1b529e256055df886e6a2999f8dad9c5908ed5fbf8b275c (identical signed JSON without final newline).
- Existing active license verified and backed up; remote PID 19384 exited 0 after graceful application close, atomic file replacement, verification of both rollback copies and restart request. Remote PID 2532 exited 0 confirming new active ID, matching inbox hash, new expiry, backup exists and one running Closer AW - Protected Edition - DRAFT PREVIEW window.

## Disposition and limits
PASS for delivery and extension of an already freshly signed renewal on one authorized laptop, using atomic replacement and restart (not native UI import). The original signer itself was not located or executed in this run; repeatable fresh issuance by the Control Center remains unproven. No automatic import, commercial installer signature, clean-install or production certification is claimed. No private keys accessed or disclosed. No work/customer computer installation or production changes. Original application binaries unchanged.

## Rollback
Close application; restore the verified prior license backup on the personal laptop if needed. Preserve backups. Do not promote staging or advance other products. Next: verify original signing utility and repeatable issuance; then isolated automatic retrieval/import with independent signature and downgrade checks.
