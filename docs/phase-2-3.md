# Phase 2.3 — OEM eligibility research (17 December 2026)

Scope: read-only research, local lab only. No live OEM access, system-level provisioning, credentials, real device control, deployment or actual certification. Existing APK and physical acceptance gates remain blocked.

## Findings
- Samsung Knox Guard has a financing program. Its public getting-started guide identifies business/Knox accounts, approval, compatible devices and licensing as prerequisites. The documented trial covers 30 devices for three months, subject to eligibility. Samsung's support policy describes devices manufactured with Android 12 or later; exact models, firmware, region and current support window must be independently checked. A current OS version alone is insufficient.
- Android Device Lock is reserved for specifically authorized financing applications. A reported feature flag is not proof of authorization or model eligibility.
- Android Management API and zero-touch permissible usage policies exclude payment-based retail financing control. Do not use them as workarounds.
- No model or provider authorization is certified for this project. The remaining brand families have no verified provider relationship in this review.
- RBI published directions for covered lenders effective 1 January 2027. Review applicability with independent Indian counsel. Financing must concern the actual device, terms and notices must be disclosed, essential access must be protected, wrongful restrictions addressed, and control relinquished after full repayment. The bank/NBFC rules describe restoration and compensation obligations; this lab does not implement a legal decision engine. The NBFC source was available in search excerpts but its full page did not load in this review. Verify the full official text before relying on it.

## Public sources
- https://docs.samsungknox.com/admin/knox-guard/get-started/get-started-with-knox-guard/
- https://docs.samsungknox.com/admin/fundamentals/kbas/kba-655-policy-update-on-knox-supported-versions/
- https://developer.android.com/reference/android/devicelock/DeviceLockManager
- https://developers.google.com/android/management/permissible-usage
- https://developers.google.com/zero-touch/permissible-usage
- https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13665
- https://rbi.org.in/Scripts/NotificationUser.aspx?Id=13672&Mode=0

## Local verification
`python -m unittest discover -q` — 124 tests passed, including 11 new research endpoint checks. The admin-only GET `/api/lab/provider-eligibility` reports static public findings and pending evidence; no POST operation, approval submission, personal data, or network connections. Dashboard button displays routes, brand families, pending review items and official source links. No changes to Android code, database schema, or earlier simulation workflows. Browser rendering not manually tested.

## Outstanding evidence
Written approval from eligible financing provider, model and region eligibility, independent legal review, informed disclosure, emergency/essential access, restoration and dispute procedures, permanent release, privacy safeguards, actual device acceptance and independent security review. None of these is certified by the report. Do not use customer devices or real data in this lab.

Next: evaluate documented sandbox availability and synthetic customer protection fixtures only; actual provider approval and build/device verification remain prerequisites to any production evaluation.
