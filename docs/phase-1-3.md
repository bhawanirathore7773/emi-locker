# Phase 1.3 — Secure enrollment integration lab

Scope: owner-operated test devices, no device-admin privileges, no OS restrictions. Debug-only app and loopback-only server. Previous source remains unchanged.

## Changes
- QR credentials must be exactly 43 URL-safe characters, expire after ten minutes, and can be redeemed only once in a SQLite write transaction.
- Admin can revoke all outstanding QR codes. Already enrolled records remain unchanged.
- Consent must be a JSON boolean; whitespace-only labels are rejected before token consumption.
- Browser cross-origin POSTs and unknown hostnames are rejected; responses have no-store, no-referrer, nosniff and frame-denial headers. These are lab safeguards, not a production security audit.
- Android clears local credentials on a 401 and allows a fresh registration. Sessions remain memory-only; app restart requires a fresh QR.

## Repeatable tests
`python -m unittest discover -v`

`kotlinc android/app/src/main/java/com/emilocker/lab/EnrollmentLink.kt android/tests/EnrollmentLinkTest.kt -include-runtime -d qr-tests.jar` then `java -jar qr-tests.jar`.

## Physical device acceptance (not executed)
Use a personally owned test handset. Start backend on loopback and use `adb reverse tcp:8000 tcp:8000`. Open android folder in Android Studio, sync with JDK 17 and SDK 35, assembleDebug and run. Verify camera permission denial and retry, QR scan/cancel, consent, expired and revoked QR, two devices with independent status, offline request failure and recovery, session expiry, app restart, rotation during request, disconnect and uninstall. No OS setting must change. Record handset, OS version, build ID and results. Rotation during requests is not verified.

## Deployment and provider gates (not implemented)
Do not expose the lab server over the internet. A production service would require HTTPS, configured trusted origins, audited tenant authentication, durable secure session handling, operational monitoring, privacy and lender compliance review. No live provider adapter is included. Obtain written approval and official financing sandbox access before any device restriction integration; confirm model eligibility, emergency and support access, recovery and release behavior with the provider. Google Android Management API and zero-touch are not permitted for retail financing restrictions. Do not use device-owner workarounds.

References: https://developer.android.com/reference/android/devicelock/DeviceLockManager ; https://developers.google.com/android/management/permissible-usage ; https://developers.google.com/zero-touch/permissible-usage
