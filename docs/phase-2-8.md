# Phase 2.8 — Final local integration audit

**Decision: GO for disposable localhost simulation; NO-GO for production, real borrower data or actual device control.** This is not an independently certified release. Existing Android and provisioning sources are unchanged. No deployment or external provider connection was made.

## Changes

- Validate existing support database schema before adding payment tables. Reject unrelated databases; existing four-table lab databases remain supported.
- Check SQLite integrity, foreign keys and logical tenant ownership on startup and in disposable backup/restore copies. Validate ticket and payment owners, payment history actors, and linked ticket tenant, owner and category. Rejected backup destinations are removed; source records remain unchanged. These are startup/backup consistency checks, not a replacement for production database constraints, RLS or protection against a privileged writer.
- Reuse local POST body limit (16 KiB) for support endpoints and add no-store, nosniff, frame denial and no-referrer response headers. No production distributed rate limiter or external identity service is included.
- Exercise payment reporting, synthetic reconciliation, support review, synthetic resolution, backup and restore via FastAPI TestClient. Old copied bearer credentials fail; a fresh synthetic admin in the restored tenant can inspect the preserved history. Neither payment nor support status confirms actual restoration.

## Evidence from this run

| Check | Result |
|---|---|
| Phase 2.7 baseline Python suite | 188 passed |
| Phase 2.8 Python suite | 197 passed (9 new) |
| Standalone Kotlin QR parser | 9 checks passed |
| Standalone Kotlin identity message | 3 checks passed |
| Dashboard and enrollment inline JavaScript | Syntax checks passed, no browser automation |
| Android build environment | NOT READY (see phase-2-8-preflight.json) |
| APK assembly/signature | NOT RUN |
| Physical device acceptance | 18 NOT RUN |
| Vendor API / live OEM sandbox | NOT VERIFIED |
| Current dependency vulnerability scan | NOT RUN |
| Production PostgreSQL, TLS, MFA, distributed rate limits, encrypted backup | NOT VERIFIED |
| Live payment gateway and webhook verification | NOT IMPLEMENTED |

The 209 automated checks are the 197 Python tests plus 12 standalone Kotlin checks. They do not include physical Android acceptance. The Kotlin checks compile plain JVM source, not the Android application. Tests use installed dependencies, not a newly resolved isolated environment.

## Local installation and verification

Extract the archive into a new directory. Use Python 3.11+ and a virtual environment. Install with `pip install -r requirements.txt`. Run `python -m unittest discover -q`. Start the original simulator using `python app.py` on 127.0.0.1:8000. For the separate synthetic support/payment service, follow the fixture setup in phase-2-6.md and API guide in phase-2-7.md; launch using `python -m support_backend.run` on 127.0.0.1:8001. Never expose either service publicly or enter real customer data. These two services are not a unified production backend.

For Android use `python android_build.py` then `python android_build.py --build` only when the selected lab build profile is satisfied (JDK 17, Gradle 8.9, SDK 35, Build Tools 34.0.0 and platform tools). See phase-2-1.md. After successful assembly and signature checks, follow phase-2-2.md for the consent-based test-phone checklist. Enrollment is app-level and the Android OS is never restricted. No Android Setup Wizard provisioning payload is supplied.

## Phase 3 — release gate closure (proposed)

1. Reproduce debug APK build and signature checks in an equipped development environment; run Android lint.
2. Perform the 18 physical-device acceptance checks on an authorised test phone with dummy data. Confirm uninstall and normal phone access remain available.
3. Replace synthetic support/payment infrastructure with an independently reviewed support and payment record service, including scoped production identity, migrations, privacy, secure storage, verified payment evidence and recovery. Do not expose local lab APIs.
4. Obtain independent legal review and documented OEM/financing eligibility. Assess provider-specific customer protection, restoration and release evidence through authorised channels. No real device command integration in this package.
5. Complete independent security and dependency review, production recovery rehearsal and acceptance. Do not launch while any mandatory gate remains unverified.

The remaining blockers are external/environmental as well as implementation gaps. More simulated tests cannot substitute for OEM approval, an APK build, physical acceptance or verified production infrastructure.
