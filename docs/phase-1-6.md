# Phase 1.6 — OEM readiness and offline provider fixtures

This release is a localhost lab, not an OEM integration. No OEM credentials, external URLs accepted by the app, outbound requests, live provider operations, or actual system restrictions are included. Fixtures are independent of registered demo devices and cannot alter their state. Do not use customer data.

## Run
Follow the existing README to start the loopback backend. In the dashboard, open OEM readiness lab and select a synthetic scenario. It previews fixed illustrative responses only. The two authenticated endpoints are GET `/api/lab/providers` and POST `/api/lab/providers/preview`; the latter accepts only a named scenario, not a device ID or credential. All provider eligibility remains unverified.

## Acceptance cases
- Enrollment report: synthetic, never an authorization.
- Unsupported device: no enrollment, review eligibility.
- Unavailable or stale provider response: real status unknown.
- Restoration: distinct from terminal release.
- Release: synthetic final state, never evidence of a real device release.
- Wrongful restriction dispute: prioritize restoration and support.

## External prerequisites (not implemented or verified)
Obtain written eligibility from the financing provider and regulated lender, exact device/region compatibility, documented borrower consent and legal review, essential access safeguards, verified restoration and permanent release acceptance. Commercial credentials must never be pasted into this lab. Any production integration requires a separately reviewed implementation by the authorized provider. Google Android Management API and zero-touch provisioning are not authorized for EMI-based device restrictions.

Official documentation:
- https://developers.google.com/android/management/permissible-usage
- https://developer.android.com/reference/android/devicelock/DeviceLockManager
- https://docs.samsungknox.com/admin/knox-guard/get-started/
- https://docs.samsungknox.com/admin/knox-guard/faq/

## Verification
46 backend unittest tests passed (37 existing and 9 added). Standalone Kotlin QR and identity checks rerun separately. Android SDK/Gradle and real provider credentials unavailable; no APK build, browser visual check, physical device verification, actual sandbox connectivity or deployment. Existing localhost simulation unchanged.
