# 010G — Delivery database tests

Target: Neon project odd-tooth-11945646, isolated branch br-wandering-grass-bf2msomx, database aw_owner. No production writes.

- Restricted aw_owner_api duplicate insertion of 010c-delivery-fixture-a with ON CONFLICT(id) DO NOTHING returned zero rows.
- Restricted aw_owner_api inserted 010c-renewal-fixture-a with created_at 60 seconds later than original.
- Restricted aw_device_api fetch returned renewal first, original second (WITH ORDINALITY).
- Restricted aw_owner_api revoked synthetic device 010c-delivery-test-a; subsequent restricted gateway fetch returned zero authenticated rows and zero deliveries.

Fixtures contain unsigned synthetic text, not real signed licenses. These tests certify database behavior only, not HTTP, signature verification, client activation or expiry enforcement. Ordering is by queue timestamp, not signed expiration; equal timestamps lack deterministic tie-breaking. Receiver currently saves multiple licenses for manual import and does not guarantee newest valid entitlement selection. Offline revocation cannot invalidate an already installed license immediately. Preview deployment remains quota-blocked at last attempt. No release approval.
