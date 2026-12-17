# Phase 3.3 — Customer native support integration

Status: source implemented; Android build and physical acceptance remain blocked. Debug local simulation only. No deployment, OEM access, remote commands or system restrictions.

## Changes

- Native screen adds a support category selector, submit and refresh buttons, ticket references, status labels and transition history. Uses only the existing device-scoped `/api/mobile/support` GET and POST endpoints on localhost port 8000.
- Authentication uses the existing memory-only device session. No staff credentials, external provider endpoints, personal data inputs or payment credentials are added. Requests remain synchronous on the existing background executor, with controls disabled while a request is active. HTTP 401 clears visible support history; local disconnect also clears it. A timeout leaves the result unknown, not a confirmed failure or success.
- Native presentation checks ticket ownership, synthetic mode, known categories and states, fixture verification flags and record limits. Network responses are bounded to 524288 decoded characters. Resolved tickets are explicitly marked simulated, not proof of access restoration or release.
- Payment history section explicitly says unavailable. Staff payment fixtures live in a separate support database with no verified customer identity mapping. Exposing them through a customer session would be inappropriate. No payment data bridge or gateway is added.
- No new backend routes or database migrations. The existing local backend and staff dashboard are unchanged.

## Verification performed

- `python -m unittest discover -q`: 218 passed (214 existing + 4 customer API contract tests).
- Standalone Kotlin compiler: 9 QR, 3 identity and 12 support presentation checks passed. These checks compile pure Kotlin only, not Android Activity or API classes.
- `python android_build.py`: preflight not ready (JDK 21 instead of configured 17, Gradle and Android SDK missing). No APK or signature evidence generated. Existing GitHub Actions workflow was not executed.

## Manual verification on an authorised spare test device

After building the debug APK using the trusted workflow in phase 3.1 and verifying its provenance, start the local server and use `adb reverse tcp:8000 tcp:8000`. Enroll using a synthetic label and QR. Refresh support history; it should initially be empty. Submit each category; refresh to see all three. Repeat an open request and check that the same ticket is returned. From the local admin dashboard review and record a simulated resolution; refresh in the app and verify that actual restoration remains unverified. Disconnect and verify visible support history is cleared. Test unavailable server and session expiration. Confirm no staff payment records are visible, and that the app can be uninstalled normally. Test rotation and process restart separately; lifecycle behavior is not instrumented or certified. Do not use actual customer data.

All native manual checks remain NOT_RUN. A real payment history UI needs a separately authorised customer identity model and payment read API. Real OEM capabilities remain outside this lab. Phase 3.1 and 3.2 release gates remain open.
