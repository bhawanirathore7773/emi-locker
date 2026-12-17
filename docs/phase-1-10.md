# Phase 1.10 — Local prototype acceptance and release readiness

**Decision: local demonstration accepted at tested source/API scope; production NO-GO.** This is not an OEM financing client, operating-system provisioning APK, actual lock, or production deployment. The Android companion is removable and only displays simulated state. Do not expose the backend beyond loopback or enter real borrower data.

## Milestone audit

| Phase | Evidence | Acceptance boundary |
|---|---|---|
| 1.1 | Demo QR, web enrollment and state ledger | Local HTTP smoke test passed |
| 1.2 | Kotlin source, QR scanner and local API | Standalone parser tested; APK and camera unverified |
| 1.3 | Single-use, consent, expiry, concurrent redemption | Backend regression passed; no Setup Wizard enrollment |
| 1.4 | Optional compatibility reports | Self-reported only; no certified models |
| 1.5 | P-256 signing, renewal and revocation | Backend and message format tested; actual Android Keystore and attestation unverified |
| 1.6 | Offline OEM fixtures | No external provider connectivity or credentials |
| 1.7 | Synthetic lifecycle and local state transitions | No real commands or durable provider queue |
| 1.8 | Synthetic recovery, terminal release, session revocation | No live offline unlock or support ticket system |
| 1.9 | Local security and privacy controls | Not independent penetration testing or current advisory scan |
| 1.10 | Fresh-copy API smoke, regression and source acceptance | No APK, physical testing or production release |

## Final changes

- Reject QR redemption at the exact expiry second (previously accepted at equality); align pending token revocation boundary.
- Startup removes expired lab identities, associated bearer sessions and cascading challenges. This is logical cleanup, not forensic deletion; active demo rows remain until released/purged.
- Added five regression/acceptance tests, including source manifest permission scope, debug-only loopback configuration and synthetic provider no-control checks. Source checks do not inspect a merged APK manifest.
- Android source version updated to 0.1.10; clarified documentation and installation requirements. No new device-control permissions, networking capabilities or external services.

## Verification in this environment

- `python -m unittest discover -q`: 92/92 backend and source checks passed (87 previous + 5 new).
- Standalone Kotlin parser: 9/9; identity messages: 3/3. Total 104 automated unit/source checks.
- Additional fresh-copy loopback HTTP smoke passed: startup, admin authorization, QR issuance, mobile demo enrollment, state transitions, release, revoked status access and purge. Temporary copy removed; server stopped.
- Direct dependency pins match installed versions. No clean dependency install or current vulnerability advisory scan; transitive pins not locked.
- Python 3.13.5, Java 21 available for standalone tests. Android SDK, adb and Gradle unavailable; JDK 17 required/recommended for documented Android build. No APK produced, no emulator or physical phone tested, no browser rendered.

## Local acceptance on your computer

1. Extract into a new directory. Create and activate a Python virtual environment; install `requirements.txt` and run `python -m unittest discover -v`.
2. Run `python app.py`; use the temporary terminal password with username `admin` at `http://127.0.0.1:8000`. Keep the server on loopback.
3. Generate a QR, use a dummy label and consent. Verify demo lock, unlock, release and purge; the phone/OS must remain unaffected.
4. Open `android/` in Android Studio. Install JDK 17, Android SDK 35 and Gradle 8.9 (no wrapper included), then run `gradle :app:assembleDebug`. Verify the merged manifest has no management or tracking privileges. Build output is a debug lab only.
5. On an emulator or an expressly authorized test phone, use `adb reverse tcp:8000 tcp:8000`. Run the app, scan the localhost enrollment QR or paste its link, verify optional compatibility consent, simulate statuses and test disconnect/uninstall. Confirm normal phone usage is always available. Remove the ADB reverse when finished.
6. Test rotation, process restart, camera denial, network loss, expired tokens and failed authentication. Record results; these Android tests are not yet executed.

## Production blockers and Phase 2 proposal

- Written lender and OEM eligibility, approved supported devices and applicable legal/privacy review are not established.
- Obtain vendor documentation and sandbox access through an authorized provider; do not substitute enterprise MDM or hidden controls. No real restrictions until independently verified lawful policy, consent, essential access, customer disputes, restoration and permanent release.
- Build customer-facing support and restoration SLA tracking, payment reconciliation and verified release records. Use synthetic fixtures until approval.
- Complete dependency advisory scan, isolated reproducible build, production authentication/tenant isolation, TLS, encrypted data storage, independent security testing and operational recovery before any deployment.

No deployment performed. The local prototype milestone count is 10/10, not 100% production readiness.
