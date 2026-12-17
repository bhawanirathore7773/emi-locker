# Phase 2.2 — Physical device acceptance preparation (blocked)

Scope: debug-only local simulation on your own authorised test phone. No system-level control, remote management agent or OEM integration. No real borrower information. Normal phone use and uninstall must remain available throughout.

## Build gate

Follow [Phase 2.1](phase-2-1.md), run `python android_build.py --build`, and retain lint/build/signature results locally. Do not proceed if a gate fails. Record the debug APK SHA-256 using `Get-FileHash android/app/build/outputs/apk/debug/app-debug.apk -Algorithm SHA256` in PowerShell or `sha256sum android/app/build/outputs/apk/debug/app-debug.apk` on Linux. Use lowercase hex in the worksheet. The worksheet does not itself check APK contents or signatures.

## Test setup

Start the lab server on the PC using `python app.py`; do not expose it beyond localhost. Connect only an authorised test phone using Android Studio and the temporary USB loopback forward described in README. Install/run the debug companion from Android Studio. Use only dummy labels and a disposable lab database. Keep QR and session credentials out of screenshots/logs. Use a separate worksheet for each model/API tested. An emulator run is useful but never counts as a physical camera test.

## Manual test matrix

All checks below are NOT_RUN in this environment. Report PASS only after observing the expected result on the specified phone.

| ID | Expected result |
|---|---|
| `launch` | App launches and clearly identifies itself as simulation only. |
| `camera_denial` | Deny camera permission; app remains usable and paste is available. |
| `camera_scan` | Scan a valid lab QR using the physical camera. |
| `invalid_qr` | Invalid/non-local QR is rejected without enrollment. |
| `consent` | Enrollment without consent is rejected. |
| `signed_enroll` | With a fresh QR and consent, signed lab enrollment succeeds. |
| `replay` | A used or expired QR is rejected. |
| `profile_opt_out` | Optional compatibility sharing stays off unless selected. |
| `simulated_status` | Refresh shows simulated status; normal OS access remains available. |
| `disconnect_network` | Remove the temporary lab connection; refresh fails safely. |
| `reconnect_network` | Restore the lab connection; refresh or renew succeeds. |
| `renew` | Signed session renewal succeeds with the existing local key. |
| `rotate` | Rotate when idle; app remains usable and can refresh. |
| `restart` | Force-stop and relaunch; fresh enrollment is required. |
| `release` | Simulated release invalidates credentials; no actual restriction exists. |
| `voluntary_disconnect` | Disconnect clears local session and attempts revocation. |
| `uninstall` | Normal Android uninstall works without special permissions. |
| `cleanup` | Temporary port forward removed and dummy records cleaned up. |

For offline testing remove the temporary port forwarding, then restore it; no device networking policy is changed. For the release case, the next status refresh/renew must be rejected after backend release; the normal phone remains usable and local disconnect remains available. For restart, verify force-stop rather than only backgrounding. Rotation during in-flight requests is a separate exploratory check: existing activity-bound requests can be interrupted and a fresh QR may be needed. No lifecycle code changes are claimed in this phase. Remove the temporary forward after tests. Reset only the disposable lab database with the server stopped, never a production database.

## Recording results

Copy `docs/phase-2-2-worksheet.json` to a private local file. Set `device_kind` to PHYSICAL or EMULATOR; enter the Android API level and lowercase APK digest. Set each result to PASS, FAIL, BLOCKED or NOT_RUN. Leave incomplete results unchanged rather than assuming success. Run:

```sh
python device_acceptance.py --evaluate docs/phase-2-2-worksheet.json
```

Exit 0 means operator-reported complete, 2 means incomplete, 1 means invalid input. The evaluator does not contact a device, verify authenticity of evidence, or certify production readiness. It accepts no IMEI, serial, credentials or user identity fields.

## Actual results

113 Python tests passed (101 existing + 12 worksheet tests). Android SDK, adb and Gradle were not available; Java 21 is present rather than the pinned JDK 17 profile. No APK, emulator or physical Android phone was tested. All 18 physical checks are NOT_RUN. No deployment or OEM control.

## Next gate

Obtain a verified debug build and conduct the manual matrix on authorised devices; separately evaluate official financing provider eligibility and legal requirements. Do not represent ordinary app registration as Android Setup Wizard enrollment.

Standalone Kotlin checks rerun: 9 QR parser and 3 identity message checks passed.
