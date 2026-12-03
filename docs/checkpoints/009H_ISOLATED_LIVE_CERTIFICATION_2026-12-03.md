# 009H — isolated live certification, 2026-12-03

Scope: disposable project prj_AWSqsK7bkuq5SvXC1BPst3q9Fl4U; READY preview dpl_C4xpq1tio4mip5h5nMdHL29ucw8U; exact host aw-owner-008q-disposable-certification-l4709xr19.vercel.app; deployed advisory-lock commit 359a1235649cf0af326f8fc37cc43362e21a8fb0.

Race run https://github.com/andygdz663/aw-owner-control-center/actions/runs/47171166934: 8 and 24 workers passed post-logout denial, 24/24 HTTP 401 each, zero unexpected, zero late successful HTTP responses. Logout HTTP 200 both. HTTP completion order does not establish DB commit ordering.

Load run https://github.com/andygdz663/aw-owner-control-center/actions/runs/47171453634 job 144485626616: completed success. Safe log at 2026-12-03T18:24:31.4917113Z confirmed exact host. 600.0 seconds, 600 requests, 600 HTTP 200, 1.0 rps, p50 682.21 ms, p95 750.62 ms, p99 789.57 ms. Invalid credentials, owner inventory, two-device enrollment/heartbeat, authenticated license fetch (no signed fixture), revoked A/active B, session reuse after logout passed. Additional overlapping logout: 20 HTTP 401, zero 200, zero other.

Scoped live certification completed. Limitations: no signed fixture, cross-device signed-license isolation not certified; deeper transactional race verification remains; Neon PITR and restoration separate. One heartbeat per second does not certify hundreds of simultaneous customers. Production NO-GO until remaining gates met. No production, root Neon, real/coworker computers, secret disclosure or billing changes. Next: isolated signed fixture authorization, transaction review and recovery certification before production authorization.
