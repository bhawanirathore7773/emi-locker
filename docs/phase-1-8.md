# Phase 1.8 — Customer recovery and permanent release

## Scope
Local, loopback-only simulation. No live provider, device target, command delivery, offline PIN, payment processing, persistent support case or operating-system restriction. The phone remains usable and the app uninstallable. Do not enter real customer data or deploy this lab.

## Recovery lab
The admin dashboard has a Customer recovery lab. GET `/api/lab/recovery` lists eight scenarios; POST `/api/lab/recovery/preview` accepts exactly one `scenario` field. Both require existing lab admin authentication. Fixtures have no side effects; outputs identify themselves as synthetic, with null actual device status and no support case created.

| Scenario | Expected lab outcome |
|---|---|
| offline_customer | Offline is not default; support and simulated restoration |
| payment_restoration | Payment report does not prove restored access |
| provider_unavailable | Unknown status and escalation |
| expired_session | Signed renewal can restore authentication, not prove device state |
| release_unconfirmed | Unknown state; no assertion of completed release |
| release_confirmed | Synthetic terminal release |
| wrongful_restriction | Prioritize support, restoration and review |
| lost_key | No bypass; support or fresh local demo setup |

## Demo release bug fix
Previous releases revoked bearer sessions only when a signed lab identity existed. Now simulated terminal release removes every session, optional compatibility profile and lab identity (including cascading challenges), irrespective of registration version. The status API rejects released records and expired sessions at the exact expiry boundary. Startup cleanup removes leftover credentials for previously released records. The old legacy mobile test now expects HTTP 401 after release instead of continuing to read released status. Other devices are unaffected. Released device/event records remain as demo audit data; complete data deletion/retention review is a separate task.

The existing Android companion's signed disconnect offers immediate local opt-out and best-effort server revocation; offline revocation cannot be confirmed. The app retains its normal uninstallability. The Android UI was not changed in this milestone. A released or invalidated session returns 401, not proof of an actual OEM release. The UI currently directs the tester to renewal or disconnect/re-enroll; real release UX needs independent provider evidence and device testing.

## Verification
- `python -m unittest discover -v`: 75 tests passed (16 additional tests).
- Standalone Kotlin QR parser: 9 checks passed; identity message: 3 checks passed (see README for commands).
- No Android SDK/Gradle detected; no APK, emulator, physical phone or OEM validation.
- No deployment, no real device management, no production readiness claim.

## Manual check
Start local backend and open the admin dashboard. Run all recovery examples; verify synthetic labels and no changes to registered demo devices or event history. Register a dummy mobile session, simulate release, confirm subsequent status requests return HTTP 401 and another demo device still works. For approved real financing integrations, independently verify restoration, essential access, customer support and permanent release with the manufacturer and eligible lender before any pilot.
