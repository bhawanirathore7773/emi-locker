# EMI Locker — local provisioning lab

This is a **simulation** with a debug-only Android companion, not an OEM client, MDM or actual phone lock. It has no device-control permissions and is deliberately bound to localhost. Do not deploy it, expose it to LAN/internet or use real borrower information.

## Run on a development PC

1. Install Python 3.11+.
2. Run `python -m venv .venv` and activate it (`.venv\Scripts\activate` on Windows; `source .venv/bin/activate` on Linux/macOS).
3. Run `pip install -r requirements.txt`.
4. Run `python app.py`. Read the generated admin password from the terminal.
5. Open `http://127.0.0.1:8000` and sign in with username `admin` and that password.
6. Generate a QR, open the displayed enrollment link on the same computer, consent and register a demo label. Refresh dashboard and simulate lock, unlock and permanent release. The QR encodes a localhost address: an ordinary phone cannot reach this URL; it is not an Android Setup Wizard QR.
7. Run `python -m unittest discover -v` for the complete backend regression suite.

The demo uses SQLite, a ten-minute single-use token (hashed in storage), explicit consent, basic local admin authentication and a simulated status/event ledger. No payment data, actual device identifiers, telemetry, background agent, push service or real OEM commands are implemented. Audit records are not tamper-proof. This is not a production security baseline. The demo database is generated at runtime.

## Production next steps

Use an authorised financing OEM provider and an eligible lender account. Verify model/firmware coverage, provider-specific enrollment (which may not be QR-based), consent, regulatory notices, restricted operation approval, protected essential access, verified unlock and permanent release. Implement a native Kotlin companion for the consent/status/payment/support experience; do not treat ordinary application enrollment as system-level provisioning. Replace demo authentication and storage with production-grade multi-tenant authentication, audited approvals, secret management and verified provider callbacks. Google Android Management API and zero-touch are not permitted for EMI-based device control.

Official references: https://developers.google.com/android/management/permissible-usage ; https://developer.android.com/reference/android/devicelock/DeviceLockManager ; https://docs.samsungknox.com/dev/knox-guard/get-started/

## Phase 1.2 — Native Android companion lab

Open `android/` as a project in Android Studio. Use JDK 17, Android SDK 35 and Gradle 8.9 (select a local Gradle distribution in Studio or install Gradle 8.9; no wrapper binary is bundled). The debug variant uses Kotlin and native Android Views, with ZXing camera scanning. Only the debug variant exists. No device-admin, accessibility, location, boot receiver, background agent or real lock permissions are used. The app can always be uninstalled and normal phone access remains available.

1. Start `python app.py` on your PC. Leave it bound to 127.0.0.1 only. Open the dashboard, generate a QR.
2. Start an Android emulator, or use an explicitly authorised test phone with USB debugging enabled. In a terminal with Android SDK platform-tools on PATH, run `adb devices` then `adb reverse tcp:8000 tcp:8000` (if multiple devices are connected, use `adb -s SERIAL reverse tcp:8000 tcp:8000`). This forwards only a local development port. Do not expose the server to the network or use real borrower data.
3. Run the debug app in Android Studio. Scan the QR shown on the PC (physical camera) or paste the enrollment link (emulator). Enter a dummy label, confirm consent and select Enroll demo device. QR must be unused and less than ten minutes old.
4. Refresh the PC dashboard. Select Simulate lock, then Refresh demo status in the app. The app displays the simulated status only; the OS remains entirely unaffected. Repeat with Simulate unlock and Simulate release. Disconnect demo session in the app to revoke its session (local opt-out is immediate, network revocation best effort; if unreachable the server token expires within one hour).
5. Remove the forward when done: `adb reverse --remove tcp:8000`.

The QR is a regular app enrollment link, not an Android setup wizard provisioning payload. The app accepts only the exact localhost lab origin; scanned content cannot select a remote server. The backend stores hashed single-use enrollment tokens and hashed one-hour mobile bearer sessions. Status is scoped to the session's own demo device. Credentials are held only in process memory; process death requires a fresh QR. The local debug HTTP connection is deliberately restricted to localhost (not production TLS). If the activity is destroyed during a request, registration may have succeeded server-side without a delivered session; generate a new QR and clean up dummy entries by resetting the local database when the server is stopped. No automatic polling, push, persistent session credentials, hardware attestation or actual OEM integration. The later Phase 1.5 adds a lab Keystore signing key. Platform feature detection is informational only. No actual lock/unlock or provider capability is verified.

### Verification
- `python -m unittest -v test_app test_mobile` — 7 tests passed in the build environment.
- `kotlinc android/app/src/main/java/com/emilocker/lab/EnrollmentLink.kt android/tests/EnrollmentLinkTest.kt -include-runtime -d qr-test.jar` followed by `java -jar qr-test.jar` — 9 parser checks passed.
- Android SDK/Gradle not installed in the build environment; APK compilation, camera, UI and emulator/physical-device testing have not been run. Run `gradle :app:assembleDebug` in `android/` after setup. No APK supplied. Direct Python dependencies pinned to tested versions, not a full dependency lock or security audit.

### Next milestone
Phase 1.3: debug-only emulator/device acceptance, camera and lifecycle checks, secure enrollment design for approved provider sandbox, HTTPS and device session lifecycle. Provider credentials and certification are required before any real financing integration. Never use ordinary Android Enterprise management as an EMI lock workaround.

## Phase 1.3 update
See [security and device acceptance notes](docs/phase-1-3.md). Backend tests: `python -m unittest discover -v`. The app remains a simulation-only debug lab; no system-level device control, no live OEM adapter, and no public HTTPS deployment. Native build and physical device acceptance remain pending.

## Phase 1.4 update
Optional device compatibility reporting and an informational brand catalogue have been added. Every device remains unverified for financing; no real control is enabled. See [Phase 1.4 acceptance notes](docs/phase-1-4.md). Run all 24 backend tests using `python -m unittest discover -v`; standalone QR parser has nine checks. Android build and physical testing remain pending. Existing SQLite databases are migrated on startup. Do not use real customer data in this loopback lab.

## Phase 1.5 update
The native debug app now uses an opt-in Android Keystore signing key for lab enrollment and explicit signed session renewal/disconnect. The old demo endpoint remains available for regression compatibility. All device status remains simulated. See [Phase 1.5 protocol and acceptance](docs/phase-1-5.md) for precise signing formats, revocation behaviour and known limitations. At that milestone, `python -m unittest discover -v` passed 37 backend tests. Standalone Kotlin QR parser (9 checks) and identity message (3 checks) passed. No Android APK or real device testing was performed. No deployment.

## Phase 1.6 update
Added an authenticated OEM readiness dashboard and seven offline synthetic provider scenarios. This is not a live adapter or an OEM sandbox connection. No real device targeting or credentials are accepted. See [Phase 1.6 readiness notes](docs/phase-1-6.md). Run `python -m unittest discover -v` (46 backend tests passed). Existing Android source remains unchanged. No deployment.

## Phase 1.7 update
Added eight isolated synthetic lifecycle scenarios to the admin dashboard. Requested state, last confirmed synthetic state, failure, unknown outcome, duplicate and stale reports, dispute restoration and terminal release are covered. No registered device or external provider is contacted or mutated by these fixtures. See [Phase 1.7 notes](docs/phase-1-7.md). Run `python -m unittest discover -v` (59 backend tests passed). No actual device restriction, durable operation queue or production approval mechanism is included. No deployment.

## Phase 1.8 update
Added eight isolated customer recovery and permanent-release support fixtures. Fixed simulated release so legacy and signed bearer sessions are revoked, including cleanup of credentials left by previous versions; status rejects sessions at expiry. See [Phase 1.8 recovery notes](docs/phase-1-8.md). Run `python -m unittest discover -v` (75 backend tests passed); standalone Kotlin checks 9 + 3 passed. No actual offline device recovery, live provider, support ticket system, APK verification or deployment.

## Phase 1.9 update
Local lab security and privacy hardening: generic validation errors, POST body size cap, process-local failed-admin rate limit, hash-based browser CSP, released demo label redaction, terminal voluntary disconnect, authenticated released-record cleanup, expired credential cleanup and POSIX database file permissions. See [Phase 1.9 audit](docs/phase-1-9.md) for scope, remaining gaps and test evidence. `python -m unittest discover -q` passed 87 backend tests; standalone Kotlin checks 9 + 3 passed. No current dependency advisory scan, APK build, device testing or deployment. Use dummy data only; not production-ready.

## Phase 1.10 — Final local prototype acceptance
See [final release readiness and acceptance](docs/phase-1-10.md). 92 backend/source tests, 12 standalone Kotlin checks and a fresh-copy loopback HTTP smoke test passed. Final QR expiry consistency and expired identity cleanup were added. Android APK build, physical acceptance, current dependency security scan and live OEM authorization are not verified. This is a completed local prototype, not a production release. No deployment.

## Phase 2.1 — Android build readiness (partial)
Run `python android_build.py` for a local build-environment preflight, then `python android_build.py --build` once all checks pass. See [build instructions and verification status](docs/phase-2-1.md). The existing Android app is unchanged except for an explicit Build Tools version. 101 Python tests and 12 standalone Kotlin checks passed. No Android build was possible in the development environment; JDK 17, SDK and Gradle were missing and download hosts did not resolve. No APK or deployment. The next gate remains successful Android lint/debug assembly and signature verification, before physical acceptance.

## Phase 2.2 — Physical device acceptance preparation (blocked)
Added an 18-check manual test matrix and operator-reported worksheet evaluator. See [Phase 2.2 guide](docs/phase-2-2.md). Run `python device_acceptance.py --evaluate docs/phase-2-2-worksheet.json`. 113 Python tests passed; no APK or physical acceptance was possible. All device tests remain NOT_RUN. No real device control or deployment.

## Phase 2.3 — OEM eligibility research
Added a read-only admin research report and dashboard section with official source links, family-level unverified compatibility and outstanding customer protection evidence. See [Phase 2.3 report](docs/phase-2-3.md). 124 Python tests passed. No live provider, certification, real controls, APK, or deployment. Android source remains unchanged.

## Phase 2.4 — Local sandbox evaluation
Added an authenticated, read-only-in-effect evidence lab with 12 fixed synthetic scenarios and seven unverified acceptance gates. See [Phase 2.4 report](docs/phase-2-4.md). 136 Python tests passed. No live vendor sandbox, real controls, APK, physical acceptance or deployment. Android code and database schema unchanged.

## Phase 2.5 — Local support tickets
Added persistent synthetic support tickets, customer session-scoped APIs, admin review workflow and status history, duplicate prevention and cascade cleanup. See [Phase 2.5 technical notes](docs/phase-2-5.md). 152 Python tests passed. No customer native ticket UI, actual payment evidence, device state mutation, real provider connection, APK, or deployment. Dummy data only.

## Phase 2.6 — Secure support backend preparation
Separate local support API on port 8001 with synthetic organization isolation, admin/agent/viewer permissions, hashed fixture tokens, fail-closed launcher and backup/restore rehearsal with credential invalidation. See [Phase 2.6 guide](docs/phase-2-6.md) and PostgreSQL design draft. 167 Python tests passed. No actual PostgreSQL migration, HTTPS deployment, production authentication, APK or live device control. Existing application and Android source unchanged.

## Phase 2.7 — Local payment reconciliation
Added synthetic INR payment reporting, duplicate and concurrent request handling, admin-only simulated reconciliation, history, and links to support tickets in the separate local support service. See [Phase 2.7 guide](docs/phase-2-7.md). 188 Python tests and 12 standalone Kotlin checks passed. No real gateway, actual payment verification, customer UI, device control or deployment. Existing Android source and provisioning dashboard unchanged.

## Phase 2.8 — Final local integration audit
See [Phase 2.8 release gate report](docs/phase-2-8.md). Added startup and backup logical ownership checks, support request-size and response-cache protection, and nine integration regressions. 197 Python tests and 12 standalone Kotlin checks passed. Android preflight remains blocked; 18 physical checks NOT_RUN. No live OEM, production payment gateway, public deployment or production certification. Phase 2 preparation is complete, production acceptance is not. Use dummy data only.

## Phase 3.1 — Android debug APK build gate (blocked)
Added a manual-only GitHub Actions debug-build workflow and APK evidence verifier with six regression tests. 203 Python tests and 12 standalone Kotlin checks passed. Actual Gradle/Android build remains blocked in this environment; no APK, cloud CI run, device install or deployment. See [Phase 3.1 build gate and CI instructions](docs/phase-3-1.md).

## Phase 3.2 — Physical acceptance evidence preparation

See [Phase 3.2](docs/phase-3-2.md) for APK/report consistency checks and the manual acceptance procedure. Actual build and all 18 device checks remain pending. `acceptance_bundle.py` validates consistency only and cannot authenticate CI provenance or signatures independently. No live financing or device control.

## Phase 3.3 — Customer native support

Native debug UI now uses device-scoped support requests and status history. Payment history is explicitly unavailable: no customer-to-staff payment mapping exists. No live payment, device restrictions or production functionality is enabled. See [phase 3.3 documentation](docs/phase-3-3.md) for tests and manual device acceptance. Android APK build remains blocked.

## Phase 3.4 — Backend preparation
Added a read-only synthetic support database migration rehearsal, companion PostgreSQL payment schema draft and optional test-only Dockerfile. See [Phase 3.4](docs/phase-3-4.md). PostgreSQL, Docker, HTTPS and production identity integration remain unverified. Existing app and Android code unchanged; no live device control or deployment.

## Phase 3.5 — OEM acceptance worksheet
Added ten read-only, unverified acceptance gates to the existing authenticated provider eligibility report and dashboard. Current lab QR remains application-only. See [Phase 3.5](docs/phase-3-5.md). 234 Python tests passed. No provider approval, actual provisioning, APK or deployment. Android code and database schema unchanged.

## Phase 3.6 — Synthetic webhook verification

See [payment verification lab](docs/phase-3-6.md). Run `python -m unittest test_webhook_lab -v` for the isolated signed receipt tests. No live gateway, HTTP webhook route, actual customer payment mapping or device operation is enabled.

## Phase 3.7 — Local security and privacy audit
Support API rejects duplicate Authorization headers; backup now validates synthetic fixtures, uses read-only source access and removes prior copied token digests. See [Phase 3.7 audit](docs/phase-3-7.md). 259 Python tests passed. Current vulnerability scanning, independent security/compliance review, APK, physical testing and live OEM/gateway access remain unverified. No deployment.

## Phase 3.8 — Final local release acceptance (production blocked)
265 Python tests and 24 standalone Kotlin checks passed. The new `python release_readiness.py` command consolidates nine unverified external gates and always returns 2 (production blocked). See [final acceptance report](docs/phase-3-8.md) and [readiness snapshot](docs/phase-3-8-readiness.json). Actual APK, physical tests, OEM approval and production security remain outstanding. No deployment; next priority is actual debug build evidence rather than additional simulation milestones.


## Phase 4.1 — GitHub CI

The committed Android lab workflow also runs on main pushes that change Android source or build verification scripts. This is a debug-only simulation build; physical testing and OEM authorization remain unverified.
