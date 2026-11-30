# 008M certification checkpoint — 2026-11-30

Scope: isolated Neon project odd-tooth-11945646; disposable certification branch br-snowy-river-bf60b5j0, recovery clone br-blue-mouse-bf8rx7js. No production changes or real device connections.

## Previously verified
- Two concurrent enroll attempts with one unexpired synthetic pairing hash: exactly one accepted, one rejected.
- Expired pairing hash rejected.
- Device A license visible to A, not B (synthetic invalid envelope used; database gateway isolation only, not end-to-end signed license).
- Revoked A heartbeat false and fetch_licenses returned zero rows.
- Expired synthetic owner session rejected by SQL expiry predicate.
- Recovery clone contained 8 devices including revoked synthetic A; cloning is not PITR.
- Initial concurrency test failed because synthetic hashes collided with existing unique token_hash; retried with unique test tokens.

## Additional bounded load check
- 20 sequential synthetic B heartbeat requests through Neon connector; 0 errors.
- Connector round-trip median 2033 ms; p95 2233 ms; min 1677 ms; max 2298 ms.
- These include connector overhead, not backend API latency. No 10-minute sustained test performed. Throughput not certified.

## Recovery blocker
- Neon create_snapshot on disposable non-root branch returned HTTP 400: "not allowed to snapshot non-root branch".
- Did not snapshot/restore default or root branch. Point-in-time recovery unverified.

## Release gate
NO-GO. Pending: 10-minute direct backend workload with throughput/error/p50/p95/p99, session revocation/logout race test, true PITR in supported isolated recovery environment, full signed-license end-to-end authorization and audit evidence. No production promotion or real device pairing.
