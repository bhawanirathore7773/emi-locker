# Phase 1.9 — Local lab security and privacy review

Scope: localhost synthetic provisioning, no system lock, background device control, OEM integration or real borrower data. No deployment.

## Findings and changes

| Finding | Change | Residual limitation |
|---|---|---|
| FastAPI validation responses could return submitted token/signature fields | Generic 422 response, no user input echoed | Not a full production logging review |
| No explicit POST request size budget | 16 KiB ASGI body cap including streamed input | No distributed traffic protection; localhost only |
| Repeated bad admin credentials | Process-local budget of 30 failed credential checks in 60 seconds; cooldown returns 429 | Does not cover all unauthenticated requests or other endpoints; local denial of service possible; not production auth |
| Browser pages lacked CSP | Hash-based script/style policy, no unsafe-inline; frame, object and external connection restrictions; camera/mic/location disabled in browser | Browser rendering and camera test not performed; native debug QR camera unaffected |
| API docs exposed | Disable automatic OpenAPI/docs routes | Not a substitute for authentication |
| Released or disconnected demo labels retained | Redact label and remove profile, key and sessions; successful voluntary disconnect is terminal | Local offline disconnect cannot confirm server-side revocation |
| Released synthetic records retained | Explicit authenticated dashboard purge of released records and linked events; active rows unaffected | Logical deletion, not forensic erasure or backup deletion; no production financial record retention policy |
| Old expired tokens/sessions/challenges retained | Startup cleanup | Not a background retention service |
| SQLite file permissions | POSIX mode 0600; Windows ACL responsibility documented | No encryption at rest or guarantee for backups |

The bundled server is loopback-only and access logging is disabled in its entry point. The rate limiter is intentionally local and process-wide; it can temporarily block valid admin credentials following repeated wrong credentials. No changes to Android system permissions or device control capability were made.

## Tests

- `python -m unittest discover -q`: 87 backend tests passed (75 previous + 12 new).
- Standalone Kotlin QR parser: 9 checks passed.
- Standalone Kotlin identity message: 3 checks passed.
- Total 99 checks. Android SDK/Gradle unavailable; Android APK and actual Keystore/camera tests not performed.
- Installed direct dependency versions match the six direct pins. `python -m pip check` reports a MoviePy/Pillow conflict in the shared container; MoviePy is not a project dependency. No isolated clean install or current vulnerability database scan was performed. Dependency vulnerability status remains unverified. Before any further release, use an isolated environment and run a current dependency advisory scanner such as pip-audit; do not treat these tests as a security certification.

## Acceptance boundaries

Only dummy data and user-authorised test devices. Keep loopback binding and the debug-only application. Never use this as a financing lock implementation. Live provider eligibility, lawful workflow, essential access, customer restoration and permanent release must be independently verified by an approved provider/lender. No live integration, deployment, system-level lock or real offline unlock in this package.
