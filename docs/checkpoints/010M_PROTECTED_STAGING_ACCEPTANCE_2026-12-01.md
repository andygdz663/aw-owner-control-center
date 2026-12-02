# 010M — Protected Edition staging acceptance

Local date 2026-12-01 (Tijuana). Scope: owner's Windows laptop, existing isolated staging database, no production changes.

## Evidence
- Existing CLI connector enrolled successfully; staging DB independently confirmed registered Windows device online and unrevoked.
- Owner authenticated in signed-delivery lab; binding verified in database. Existing signed seven-day renewal queued via owner UI; database independently confirmed correct binding and license ID.
- User ran staging receiver; HTTP 200 returned, file saved to local inbox. Remote check confirmed matching payload, signature, license ID, and unexpired status. Received SHA256 F9F45767E5DC310EC013045FE91A4D4C20DC9ECA33E8CA52A95F44BD97E15797.
- Closed application confirmed remotely. Original naturally expired license fixture installed temporarily via atomic replace; valid original backup hash verified. No system clock changes. User reported Activation screen, then imported delivered signed file and reported main screen opened.
- Remote PowerShell PID 12320 exit 0 independently confirmed installed ID c89d3d0a-16f1-45b9-8ec4-977621013c88, delivered payload and signature match, expired false, expiry 2026-12-08 00:31:09 UTC, valid backup preserved. Running app PID 8772 window title Closer AW - Protected Edition - DRAFT PREVIEW.

## Limits / remaining gates
This proves remote delivery of an already signed renewal and expiry-to-valid reactivation on one owner's laptop. Fresh issuance and extending an existing valid entitlement from the dashboard are not proven; signing remains local, receiver and import are manual, staging CLI relies on owner's Vercel authentication, and production/customer release remains uncertified. Draft preview and unsigned installer remain release blockers. Other products not in this test. No private keys or credentials stored in this checkpoint.

## Next
Generate a new signed renewal with the existing original signer, queue it for the same binding, retrieve and import, verify a new ID and later expiry. Preserve backup and current working app; no production promotion. Rollback: close app and restore verified valid backup if needed.
