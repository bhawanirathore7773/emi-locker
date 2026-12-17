# Phase 1.7 — Isolated synthetic lifecycle verification

This milestone adds a local, deterministic test fixture only. No real devices, device commands, provider connections, device restrictions, persistent operation queue, or actual approval workflow are implemented. The existing lab enrollment and status simulation are unchanged. Do not use actual borrower data or deploy this lab.

## Run

Start `python app.py`, open the localhost dashboard, and select a scenario under **Synthetic lifecycle verification**. The authenticated GET `/api/lab/lifecycle` lists the scenarios; the authenticated POST `/api/lab/lifecycle/preview` accepts only a named scenario. No device identifier, credential, live mode, or caller-provided approval is accepted. Results are disposable and separate from registered lab device state and its audit events.

The timeline displays the requested state, last confirmed *synthetic* state (`confirmed`), operation outcome, dispute flag, and an ordered event label. A last confirmed state is not a current state assertion when the outcome is unknown or failed. The response always sets `actual_device_status` to null and `real_control` to false. The review flag inside the synthetic fixture is not evidence of real approval.

| Fixture | Expected result |
|---|---|
| confirmed_cycle | Requested and confirmed states differ until synthetic acknowledgement; restore access at end |
| duplicate_request | Repeated synthetic operation reference ignored |
| offline | Outcome unknown; last confirmed state unchanged; simulate recovery |
| provider_failure | Failure does not assert success; simulate restoration |
| stale_confirmation | Old synthetic report ignored after superseding request |
| dispute_restoration | Further simulated restriction blocked; restoration succeeds |
| permanent_release | Synthetic release is terminal |
| missing_review | Simulated restriction rejected |

## Verification

- `python -m unittest discover -v` — 59 backend tests, including 13 new tests.
- Standalone Kotlin QR parser and identity message tests are unchanged; Android APK, camera, actual Keystore and OEM behavior require separate testing.
- Test fixture timeline is not a durable or tamper-evident audit log. No real administrative approval, retry scheduler or multi-tenant production service is implemented.

Next milestone: local recovery/release acceptance scenarios, including customer support, expired session recovery, and inability to confirm release when the provider is unreachable. Actual system access and provider certification remain external prerequisites.
