# Phase 3.4 — Backend preparation, local lab only

## Implemented
- Read-only SQLite source snapshot, synthetic schema and record validation, row counts, in-memory credential replacement and restore comparison. No credentials, customer IDs or transaction references appear in the report. No migration output or external connection is created. Use dummy data only; the checks cannot prove provenance of data.
- Companion PostgreSQL design draft for synthetic payment records, tenant/owner/category composite foreign keys and default-deny RLS (no permissive policies or runtime grants). Earlier support schema is still a draft. No production schema has been applied.
- Optional test-only Dockerfile, non-root test process and exclusions for local databases, environment files and build outputs. It exposes no application port and is not a production image. Base image and dependencies have not been scanned or locked by digest.

## Run
From the project root, after installing requirements:

```sh
python -m unittest discover -q
python -m support_backend.migration_rehearsal support-lab.sqlite3
```

Use an existing disposable support-only fixture database created by the documented local service. The rehearsal opens the source read-only, snapshots and restores in memory and emits counts only. It never changes the original credential or database. Stop local writes for a predictable rehearsal. There is no encrypted backup or disaster recovery claim. It is a small-fixture tool, not a large database migration utility.

Optional test container (not run in this environment):

```sh
docker build -f Dockerfile.lab -t emi-support-lab-tests .
docker run --rm --network none emi-support-lab-tests
```

## Release gates — all unverified
| Gate | Status |
|---|---|
| PostgreSQL live schema migration, rollback and RLS tests | NOT RUN |
| Production HTTPS and trusted reverse proxy | NOT RUN |
| OIDC/MFA and short-lived staff sessions | NOT IMPLEMENTED |
| Secret manager and distributed rate limiting | NOT IMPLEMENTED |
| Encrypted backups and recovery on disposable PostgreSQL | NOT RUN |
| Docker image build and dependency scan | NOT RUN |
| Independent security/privacy audit | NOT RUN |
| Native APK and physical device acceptance | BLOCKED |
| Live payment gateway and OEM authorization | NOT VERIFIED |

Before any public service: choose a reviewed identity provider, establish tenant membership from verified identity, test non-owner database roles and cross-tenant policy denial, configure HTTPS and trusted proxy restrictions, add secret rotation and rate limits, and verify encrypted backups and independent security review. Existing launchers remain loopback-only simulation; do not publish them. No real device control or live gateway is enabled. No deployment.
