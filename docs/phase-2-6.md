# Phase 2.6 — Secure backend preparation (support-only lab)

Scope: isolate synthetic customer-support records from the original provisioning simulator. This is not production infrastructure and not a real-device management service. The original application and native source are unchanged. No deployment.

## Run locally

Install the existing requirements and run the separate support service from the project root:

```sh
python -m support_backend.run
```

It listens only on 127.0.0.1:8001. There are no default users or credentials. For disposable fixture testing only, set `SUPPORT_SEED_FIXTURES=yes` for one launch (PowerShell: `$env:SUPPORT_SEED_FIXTURES='yes'`). The six synthetic bearer tokens are printed once on that launch; do not share or log them, unset the variable afterward. Each seed run adds new fixture accounts. Delete the disposable database to reset; do not store real customer information. Use `Authorization: Bearer <fixture token>` on the following routes:

- `GET /support/tickets` — scoped ticket list.
- `POST /support/tickets` — JSON `{"category":"restoration"}` (also payment_dispute or permanent_release).
- `POST /support/tickets/{ticket}/update` — `{"action":"review"}` or admin-only `record_simulated_resolution`.

The service accepts no phone identifiers, free-text payment evidence, external providers or device commands. All status responses distinguish simulated resolution from actual restoration/release. The separate API does not change the earlier dashboard or Android app.

## Tenant and role isolation

The server derives organization and role from the authenticated fixture token, never from the submitted request. Admin sees and reviews tickets in its own organization; agent creates and sees only own tickets and can move them into review; viewer can read within its own organization only. Admin alone can record a synthetic resolution after review. Tenant mismatch returns 404 for ticket updates. Unknown fields fail with generic validation errors. Tokens are high-entropy and stored as hashes. This fixture authentication has no expiry, MFA, or revocation API; production must replace it with a reviewed identity provider.

## Configuration and backup rehearsal

`SUPPORT_MODE=lab`, `SUPPORT_HOST=127.0.0.1`, `SUPPORT_REAL_DEVICE_CONTROL=false`, `SUPPORT_DB=support-lab.sqlite3` are defaults. The launcher rejects a production mode, non-loopback host, real control flag or a database named demo.sqlite3. Keep the database separate from other projects; never point it at real data. The launcher's guard is not a substitute for OS/network controls. The service factory is for tests.

`support_backend.backup.copy_database` uses SQLite's backup API to create a new destination (no overwrite), checks database integrity and foreign keys, checks the four-table lab schema and invalidates copied bearer credential hashes. The original remains untouched. Test restores use a second new destination. This proves synthetic data recovery and credential invalidation, not recovery of operator login: the copied identities have no usable tokens and there is no production account recovery workflow. Backups are not encrypted; use only dummy data. Production backup encryption, retention and disaster recovery tests remain mandatory.

## PostgreSQL and HTTPS preparation — design only

The migration draft `postgres-support-draft.sql` is a proposed support schema, not an executed migration. Before using it, provision a disposable PostgreSQL instance, apply migrations under a separate schema-owner role, test cross-tenant joins, ensure a non-owner API role does not bypass tenant policy, add row-level security and safe per-transaction tenant context tied to verified identities, verify backup and rollback, and conduct independent review. Do not move real data until these gates pass. No PostgreSQL instance was connected.

Before any public hosting: terminate HTTPS with a reviewed reverse proxy, restrict trusted proxy and host headers, enforce TLS, use a secret manager and short-lived credentials, add MFA and distributed rate limiting, impose request limits and pagination, implement ticket retention and data rights, test backups and restoration, enable redacted audit logging, and complete privacy/security review. No public listener, TLS certificate or reverse-proxy configuration was deployed. Provider authorization and real-device acceptance remain separate outstanding gates.

## Verification

Run `python -m unittest discover -q`. Tests cover unauthorized requests, tenant/agent isolation, read-only role, admin review, invalid transitions, injected organization, absence of control endpoints, credential hashing, backup/restore and configuration restrictions. Previous suite remains included. Android APK compilation and physical testing remain pending.
