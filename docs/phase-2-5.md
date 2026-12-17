# Phase 2.5 — Local customer support and recovery

Scope: a localhost-only, dummy-data support ticket module. No real customer data, provider network connection, payment validation, or device control. Ticket resolution is explicitly synthetic and does not alter even the simulated device state. No Android changes or deployment.

## API

- `GET /api/mobile/support`: list the authenticated demo session's tickets only.
- `POST /api/mobile/support`: create or return an open ticket with a fixed category (`restoration`, `payment_dispute`, `permanent_release`). The server derives the device from the bearer session. No arbitrary device IDs, free-text messages, payment evidence, or contact information are accepted.
- `GET /api/lab/support`: admin-only latest 100 tickets.
- `POST /api/lab/support`: admin-only create for a registered, non-released dummy device. JSON: `device`, `category`.
- `POST /api/lab/support/{ticket}/update`: admin-only synthetic state transition. JSON: `action`.

The transition graph is OPEN → IN_REVIEW → AWAITING_EVIDENCE (back to IN_REVIEW) or SIMULATED_RESOLVED (reopen to OPEN). Every transition creates a timestamped history record. A unique partial index and immediate write transaction avoid duplicate open tickets of the same category per device, including concurrent requests. A reopened ticket cannot conflict with another open ticket. Limits: 30 records per device and 60 history entries per ticket. All outputs explicitly mark actual restoration/release unverified.

## Local dashboard and privacy

Start `python app.py`, open `http://127.0.0.1:8000`, authenticate using the terminal credentials, and enroll a dummy device using the existing QR. Refresh the support section, select its reference and category, create a ticket, review it and record a simulated resolution. Observe the timeline. The device state is unchanged. Customer-side endpoints are available for API testing; the native app has no ticket UI yet. There is no ticket access after session revocation; post-release customer assistance requires a separate, independently authenticated production design. Admin can review historical demo tickets until released-record purge. Foreign-key cascades delete tickets and history on purge. No free text or actual financial information is collected. Startup migration is additive and idempotent. Retention is manual via released-record purge; production retention, role separation, support SLAs and independently confirmed provider evidence are not implemented.

## Verification and open gates

`python -m unittest discover -q`: 152 tests passed (16 added). Standalone Kotlin parser and identity checks and dashboard script syntax were checked separately. APK build, native customer UI, manual browser/device acceptance, live OEM access, payment reconciliation and production compliance remain unverified. The support module is not a real support service and must not be exposed outside localhost.
