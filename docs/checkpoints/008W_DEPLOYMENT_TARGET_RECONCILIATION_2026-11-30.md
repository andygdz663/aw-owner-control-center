# 008W — Deployment target reconciliation (2026-11-30)

Owner approval received for isolated certification only.

- Explicit deployment API `target=preview` returned HTTP 400: Vercel deployment API accepts `production`, `staging`, or custom environment identifier. **No preview deployment was created from that rejected request.**
- Existing separate test project `prj_AWSqsK7bkuq5SvXC1BPst3q9Fl4U` has deployment `dpl_4EzpdfBF83FqFAeQxSyu2wrg772T`, READY, from branch `feat/008k-isolated-preview`, URL `https://aw-owner-008q-disposable-certification-9fhn6q9sf.vercel.app`, with `target=null` returned by deployment API. This is consistent with an unstated target but **does not certify environment variables actually loaded**.
- Checked project environment variable metadata without decrypting secrets. Preview contains `AW_OWNER_PASSWORD`, `AW_OWNER_TOTP_SECRET`, `AW_OWNER_DATABASE_URL`, `AW_DEVICE_DATABASE_URL`, and `AW_PAIRING_DATABASE_URL`. Production includes all except TOTP. This is only configuration metadata, not runtime connection proof.
- Updated `tools/certify_008q.py` on isolated GitHub branch to target this latest READY deployment instead of the earlier staging-target URL, commit `07ff1b62208e57b379ec37fb1cae02b3a9ca10aa`.
- Browser connector could not access originating browser context in this chat; GitHub connector exposes no secrets management or workflow dispatch APIs. An authorized user must set the three encrypted GitHub environment secrets in GitHub settings. No secrets were exposed, extracted, or sent in remote commands.
- No authenticated API smoke, A/B isolation, HTTP concurrency, 10-minute authenticated load, or Neon PITR certification was performed in this step. Production NO-GO.
