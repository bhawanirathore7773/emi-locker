# Phase 3.6 — Payment verification lab

Status: local verification module, not a production gateway integration.

## Changes
- `support_backend/webhook_lab.py`: isolated in-memory synthetic receipt ledger. Authenticates exact raw bytes and timestamp using HMAC-SHA256; constant-time comparison, five-minute timestamp tolerance, strict JSON field validation, duplicate-key rejection and 4 KiB input bound.
- Serializes event processing within one process, rejects conflicting event IDs, validates synthetic capture/reversal sequence and exact reversal amount. Capacity exhaustion rejects new events without evicting replay records.
- No HTTP route, gateway credentials, live payments, actual customer mapping or device operations. Existing support API and its tenant/owner authorization are unchanged. The ledger is lost on restart; no production durability or multi-process guarantee. No actual payment or restoration is verified.
- `test_webhook_lab.py`: 18 unit tests including invalid key/signature, timestamp, tampering, replay, concurrent replay, reversal, malformed JSON, size and capacity.

## Run
`python -m unittest test_webhook_lab -v`

`python -m unittest discover -v`

## Production gates
Select an approved gateway and use its exact signature and event formats. This lab's timestamp-prefixed signature is NOT Razorpay's protocol. Razorpay documents HMAC over the raw body and a provider event ID header; events may arrive out of order. See https://razorpay.com/docs/webhooks/validate-test/ and https://razorpay.com/docs/webhooks/best-practices/ .

Required before real payments: verified merchant account and sandbox, HTTPS, secret rotation, durable transactional event deduplication across restarts/workers, reconciliation against provider API and known orders, currency/amount/account binding, explicit customer-to-payment mapping with access control, refund/partial refund and dispute handling, audit retention, independent security review. Payment reconciliation must not directly change a phone's state. Keep restoration/support available independently. Do not deploy this lab.

Android APK, physical device tests, OEM approval, PostgreSQL migration and production HTTPS remain unverified. No changes to Android, database schema, or existing API routes.
