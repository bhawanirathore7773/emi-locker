# Phase 3.7 — Local security and privacy review

## Scope and outcome
Targeted source review and local regression verification of the synthetic support/payment service, backup/recovery, existing provisioning simulation, authentication tests, and Android manifest. This is not a penetration test, compliance certification or approval to deploy. No real customer records, OEM credentials, gateway transactions or devices were used. No deployment or real device operations.

## Findings and changes
- Support bearer authentication previously relied on a single parsed header without explicitly rejecting multiple Authorization headers. The support service now rejects ambiguous credentials on read and write routes (401), without reflecting tokens. Tenant and role constraints remain unchanged.
- The disk backup previously checked logical ownership but did not require the full synthetic fixture validation. It now rejects non-fixture data and invalid history, opens the source read-only, rejects source symlinks, and removes a failed destination. It requires the current synthetic support schema (legacy databases must be separately reviewed before migration).
- Copied bearer digests are rotated as before; secure_delete and VACUUM now additionally reduce remnant digest exposure in the exported SQLite file. This is not secure erasure of the original, backups or underlying storage. Backup encryption and retention controls remain pending. Existing destination files are not overwritten.
- Existing standalone signed receipt verifier, ticket ownership checks and privacy release regression tests were rerun. The verifier is synthetic and in-memory, not a live payment gateway. The support service has no actual device operation routes.

## Test evidence
Run `python -m unittest discover -q`. Baseline: 252 tests passed. Updated: 259 tests passed (7 new tests). The new tests cover duplicate authorization on reads/writes, legitimate single-header access, non-fixture backup rejection, invalid payment history, read-only source preservation, copied token digest removal, restored access validation and source symlink rejection. The Kotlin checks and actual Android build were not rerun; Android source unchanged.

## Dependency review
Direct installed versions matched requirements.txt during the review: FastAPI 0.128.2, Uvicorn 0.48.0, qrcode 8.2, httpx 0.28.1, Pillow 12.3.0, cryptography 46.0.4. Starlette 0.50.0 was present as a transitive dependency. `python -m pip check` reported a shared-environment MoviePy 2.2.1/Pillow conflict; MoviePy is not a project requirement. This is not a clean isolated dependency verification. Neither pip-audit nor osv-scanner was available. A current vulnerability scan of the resolved Python and Android dependency graphs remains NOT_RUN. Use an isolated environment, review current advisories, and record evidence before considering release.

## Remaining release gates
- Android APK compilation, independent signature verification and physical testing: NOT_VERIFIED.
- Actual OEM financing authorization and model-specific acceptance: NOT_VERIFIED. Ordinary lab QR is not OEM financing provisioning. No hidden control or location monitoring.
- Production PostgreSQL, HTTPS, MFA/identity provider, distributed rate limits, encrypted backups and recovery drills: NOT_VERIFIED.
- Real gateway integration and customer identity mapping: NOT_VERIFIED.
- Independent security/privacy and applicable lender/OEM compliance review: NOT_VERIFIED. Verify essential access, disclosure, dispute resolution, restoration and permanent release with qualified reviewers. No production approval is inferred from passing local tests.

## Next step
Phase 3.8: consolidate release evidence and explicitly block production acceptance until the outstanding gates have independently verifiable evidence. Keep the project local and synthetic.
