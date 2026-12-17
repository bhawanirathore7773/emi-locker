# Phase 2.4 — Local sandbox evaluation (17 December 2026)

## Scope and public research
This is a local synthetic evidence evaluator, not a Samsung or Google sandbox connection, API adapter, certification, or actual phone management. Samsung documents trial licensing and approval before REST access; Android Device Lock is a restricted financing framework. No account or entitlement was tested. A trial alone is not proof of approval or compliance. Public references:

- https://docs.samsungknox.com/dev/knox-guard/get-started/
- https://docs.samsungknox.com/admin/knox-guard/how-to-guides/manage-licenses/
- https://developer.android.com/reference/android/devicelock/DeviceLockManager

## Local verification
Start the existing localhost lab, sign in, open Provider sandbox evidence lab, load readiness and scenarios, and review a sample. The authenticated GET `/api/lab/sandbox` lists 7 outstanding evidence gates. POST `/api/lab/sandbox/preview` accepts only a named, fixed synthetic scenario. Twelve examples cover enrollment, unsupported model, timeout, malformed response, access denial, rate limits, restoration sample/pending, release sample/pending, missing essential access evidence and dispute. All results have `acceptance: NOT_VERIFIED`, null actual device status, and no real control. Error examples are static synthetic observations, not real transport errors or a vendor response parser. No provider credentials, real targets, or raw provider payloads are accepted. No database changes, actual commands, or outbound calls. Customer protection gates cannot be marked passed by the local interface.

## Acceptance gates still outstanding
Written authorization and designated test environment, eligible dedicated hardware, verified emergency and essential access, verified restoration and dispute process, permanent release evidence, independent security and compliance review. APK and physical-device testing also remain pending. No real customer data or deployment. Android code and DB schema unchanged.

## Tests
Run `python -m unittest discover -q` (136 tests passed, 12 new). Standalone Kotlin QR and identity checks: see README. Dashboard JS syntax checked with Node; manual browser rendering not tested. Next: customer support and recovery workflow for the local lab.
