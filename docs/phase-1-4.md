# Phase 1.4 — Compatibility reporting (local lab)

This is a simulation, not a financing product or Android Setup Wizard provisioning. No system settings, lock, surveillance, persistent administrator access or actual financing commands are implemented.

## Test workflow
1. Run the backend and open the admin dashboard using the credentials printed on startup. Keep the server bound to loopback.
2. In Android Studio open `android/`, sync, and run the debug app on an owned test device. Follow README for ADB reverse.
3. Observe locally displayed model, manufacturer, Android version and framework flag. Generate a QR, scan it and review consent. Optional compatibility sharing defaults off.
4. Enroll with optional sharing off; admin dashboard should report NOT_REPORTED. Repeat with a fresh enrollment and optional sharing on; dashboard should report the model and framework flag. Financing eligibility remains UNVERIFIED in both cases.
5. Simulate lock/unlock and refresh. Confirm the physical device remains fully usable. Successful disconnect or release deletes the shared profile. If disconnect is offline, local opt-out is immediate but server-side deletion is not confirmed; use admin release to remove the profile. Session expiry alone does not delete the profile.

## Data and API
- Optional `profile` on POST `/api/mobile/enroll`: manufacturer, brand, model, android_release, sdk, device_lock_feature and explicit share_consent. Strict schema rejects extra profile fields and invalid types.
- GET `/api/mobile/status`: authenticated session's assessment only.
- GET `/api/devices`: admin-only profile and assessment.
- GET `/api/compatibility/catalogue`: admin-only informational brand families, no certification claims.
- Existing databases migrate by creating a separate `device_profiles` table; missing profile is NOT_REPORTED. REPORTED_PRESENT and REPORTED_ABSENT describe a client claim, not a trusted attestation. All eligibility remains UNVERIFIED and real_control false.
- No serial, IMEI, location, full firmware fingerprint or patch-level information collected. The lab database and profiles must not contain real customer data.

## Verification
`python -m unittest discover -v`: 24 tests passed, including 10 compatibility regressions. Standalone Kotlin QR parser: 9 checks passed. Android SDK/Gradle and a physical device were unavailable, so APK compilation, camera behavior and actual device compatibility remain unverified. No deployment or real OEM integration performed.

Reference: https://developer.android.com/reference/android/content/pm/PackageManager#FEATURE_DEVICE_LOCK and https://developer.android.com/reference/android/devicelock/DeviceLockManager
