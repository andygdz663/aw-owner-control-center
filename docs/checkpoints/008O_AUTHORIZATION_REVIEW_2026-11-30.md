# 008O — Runtime authorization review (2026-11-30)

## Scope
Read-only permission audit on disposable Neon branch `br-snowy-river-bf60b5j0`, project `odd-tooth-11945646`, database `aw_owner`. No changes to production, root/default branch, or live devices.

## Verified
- `aw_device_api`: no direct SELECT privilege on `public.devices`, `public.license_delivery`, or `public.sessions`.
- `aw_pairing_api`: no direct SELECT privilege on these three tables.
- `aw_owner_api`: direct SELECT privilege on all three tables; table grants also include INSERT/UPDATE/DELETE on selected operational tables.
- Device gateway uses SECURITY DEFINER functions `aw_device_gateway.heartbeat(p_hash,p_version)` and `aw_device_gateway.fetch_licenses(p_hash)`.
- Pairing gateway uses SECURITY DEFINER function `aw_pairing_gateway.enroll(p_code,p_id,p_label,p_hash,p_platform)`.
- Prior 008N 10-minute unauthorized HTTP workload passed: 617/617 expected 401 in 600.75s, no unexpected statuses; p50 61.35ms, p95 79.99ms, p99 182.99ms.

## Interpretation
Device/pairing roles are blocked from raw table reads, consistent with gateway-only access. Owner API role has broad direct reads; this is not itself proof of exploitation but requires authenticated backend authorization review and least-privilege hardening before production.

## Outstanding release gates
1. Verify actual backend's authenticated owner/device authorization and cross-device isolation using disposable backend/database; no real credentials or devices.
2. Verify concurrent HTTP session revocation/token reuse.
3. Execute supported isolated point-in-time restore and validate integrity; non-root branch snapshots are unsupported in this environment.
4. Run authenticated workload, not only unauthorized negative path.

**Release decision: NO-GO.** Do not change production or root/default branch without separate authorization.
