# Phase 3.5 — OEM eligibility and acceptance worksheet

Date: 2026-12-17. Scope: local, read-only research and acceptance preparation. Not certification or a live integration.

## Verified public documentation
- Samsung Knox Guard requires approval; financing tenant selection and licensing are provider-specific. See https://docs.samsungknox.com/admin/knox-guard/get-started/get-started-with-knox-guard/ and https://docs.samsungknox.com/admin/knox-guard/get-started/tenant-domains/ . Exact model, market and firmware support must be independently confirmed.
- Android Device Lock is a special system-authorized financing framework, not a privilege granted by ordinary application QR registration: https://developer.android.com/reference/android/devicelock/DeviceLockManager .
- Google Android Management API and zero-touch provisioning exclude device financing use: https://developers.google.com/android/management/permissible-usage and https://developers.google.com/zero-touch/permissible-usage .

## Changes
`oem_acceptance.py` provides ten fixed, read-only acceptance checks. Existing authenticated GET `/api/lab/provider-eligibility` now includes the worksheet. Dashboard displays decision, verified count, QR classification and outstanding checks. No approval can be submitted through the endpoint, and no credentials, customer data, device targets or vendor calls are accepted. Ordinary lab QR enrollment is application-only; vendor-specific enrollment is unverified. All ten checks are NOT_VERIFIED and production readiness is false.

## Acceptance requirements
Independent written provider approval, exact model/firmware/market eligibility, permitted enrollment method, lender/contract review, informed consent, essential and emergency access, prompt restoration and dispute support, permanent release, privacy review, and physical device/security acceptance. Obtain evidence through the provider and qualified reviewers, not this lab. Public sources do not prove any of these gates are met. No real device management, surveillance, or bypass is added.

## Tests and limitations
`python -m pytest -q`: 234 passed, 27 subtests passed, including eight new tests. Previous Android source and database schema unchanged. Standalone Kotlin checks not repeated. No APK, physical test, actual provider approval or live payment integration; PostgreSQL/HTTPS and independent security/compliance audit remain pending. No deployment.
