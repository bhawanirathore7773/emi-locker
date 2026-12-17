# Phase 2.7 — Local payment reconciliation prototype

## Scope and safety boundary
The separate loopback support service (port 8001) now supports synthetic INR payment reports, reconciliation, history and support-ticket links. No bank, payment gateway, real customer account, real borrower identifier, provider API, device command, or actual restoration is integrated. Use dummy data only. The original provisioning application, Android source and HTML dashboard are unchanged. This is an API-level prototype, not a payment processing service or production financial ledger.

## Run
Install the existing requirements and run `python -m unittest discover -q`. Start the local service with `SUPPORT_SEED_FIXTURES=yes python -m support_backend.run` on Linux/macOS, or set `$env:SUPPORT_SEED_FIXTURES='yes'` then run `python -m support_backend.run` in PowerShell. Fixture bearer tokens are printed locally: do not share them. Existing database files are upgraded on startup. Backup before migration; no public binding or production mode is supported.

Use an agent or admin fixture token in `Authorization: Bearer TOKEN` to report a synthetic payment. Example request body: `{"reference":"LAB-PAY-EXAMPLE","amount_paise":300000}`. Use a fixture admin token from the same organization to reconcile the returned payment ID with `{"fixture_evidence":"matching_demo_receipt"}`. The fixed expected amount is 300000 paise (INR 3000); missing or reversed fixture evidence, or an amount mismatch, yields NEEDS_REVIEW. Evidence is manually selected synthetic data, not an authenticated gateway receipt. Every result explicitly sets actual_payment_verified and actual_restoration_verified to false.

## Endpoints
- GET /support/payments — own records for agents; organization records for admins/viewers.
- POST /support/payments — report fixture; exact same reference/owner/amount is idempotent, conflicting reference returns 409.
- POST /support/payments/{payment}/reconcile — admin-only fixture reconciliation, with timestamped history.
- POST /support/payments/{payment}/request-support — create or retrieve linked restoration or payment_dispute support ticket. Available regardless of reconciliation status. No actual device state changes. Existing support endpoints handle ticket review.

Three new SQLite tables: payment_fixtures, payment_history, payment_support_links. All writes use explicit immediate transactions, parameterized SQL and tenant-scoped checks. Amounts use integer paise, not floating point. Reference uniqueness is scoped to a synthetic organization, not a real gateway. Backup rehearsal now accepts both old and new known table inventories and invalidates copied fixture credentials. Existing support schema migration is additive. Audit history is local SQLite, not immutable or signed. No customer-facing history UI or payment dashboard is added. Role/tenant isolation applies to this separate service only.

## Evidence
188 Python tests passed (21 new); standalone Kotlin QR parser 9 checks and identity message 3 checks passed. Tests cover concurrency, invalid amounts, duplicate review, amount mismatch, reversal, isolation, support requests independent of payment status, migration and backup. Native APK, actual payment gateway, real customer data, live OEM access and deployment were not tested.

## Remaining gates
Android build and physical acceptance; verified OEM authorization; production HTTPS, database migration, encrypted backup, production authentication, dependency scan, payment gateway signed webhooks and independent transaction verification; payment refund/chargeback accounting, customer-facing UI and real settlement reconciliation. Independent compliance and security review remain required. No deployment.
