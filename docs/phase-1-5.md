# Phase 1.5 — Opt-in lab identity and authentication

## Scope
Local, simulation-only, debug app for authorised test devices. No OS restrictions, administrator access, hardware identifiers, remote agents, background jobs, or production OEM integration. Users can exit, disconnect and uninstall. The server remains loopback-only. Do not use real customer information.

## Protocol
- New Android enrollment generates a P-256 signing key in Android Keystore. The public key is DER SubjectPublicKeyInfo encoded in standard Base64; ECDSA signatures are DER encoded in Base64. The private key is not exported by app code. Hardware-backed storage and attestation are not verified.
- POST `/api/lab/identity/enroll` takes the existing QR enrollment fields plus `proof` with `public_key` and `signature`. Proof signs the exact ASCII message `EMI-LAB-IDENTITY-V1\nenroll\n<QR token>\n`. Verification occurs before atomic QR redemption. It proves possession of a signing key, not a unique physical phone, OEM eligibility or the integrity of the label/profile fields.
- POST `/api/lab/identity/challenge` takes `device` and `purpose` (`renew` or `disconnect`). It returns a random challenge valid for 60 seconds. Only one outstanding challenge per identity is stored; issuing another supersedes it.
- POST `/api/lab/identity/prove` additionally takes `nonce` and `signature`. The signed ASCII message is `EMI-LAB-IDENTITY-V1\n<purpose>\n<device>\n<nonce>`. Verification and challenge consumption occur in a single write transaction. Successful renewal revokes the previous bearer token and issues a new token with at most one hour validity. The identity expires after 24 hours; renewal cannot extend it. Status uses a read-only bearer token, not per-request proof of possession.
- Signed disconnect revokes the identity, challenges, sessions and optional model profile. Admin simulated release also revokes signed identities and sessions. Legacy demo enrollment remains supported and has the previous release behaviour. Signed identities cannot be disconnected via the legacy bearer-only endpoint.
- Native app session and device reference stay in process memory. A fresh process discards the previous lab key on startup and requires new consent/QR; no automatic re-enrollment or persistent recovery. Disconnect clears local session immediately and attempts signed server revocation and local key deletion. Offline or interrupted requests may leave server records until manual release/reset; existing bearer tokens expire within an hour, identities within 24 hours. Expiration blocks authentication but does not itself erase stored records.

## Acceptance
1. Start local Python backend, generate QR and launch debug app on your own authorised test device using the existing ADB reverse instructions in README.
2. Scan, consent and enroll. Verify dashboard registration; the phone remains usable regardless of simulation state.
3. Refresh status, select Renew demo session, then refresh again. Verify old bearer token rejected in backend tests.
4. Disconnect and confirm server revocation. Repeat with offline disconnect; local opt-out should still be immediate and app must indicate unconfirmed server revocation.
5. Test app process restart, rotation, camera, key generation failure and server failure. Fresh QR is required after process restart. An interrupted enrollment can leave a dummy record; release it using dashboard or reset the local database with the server stopped.

## Verification and gaps
37 Python regression tests passed, including 13 identity tests. 9 standalone Kotlin QR parser and 3 Kotlin protocol-message checks passed. Android SDK, Gradle, APK compilation, camera, Keystore on-device execution and lifecycle tests remain pending. No real financing operation is implemented. No public HTTPS service is available. The local lab has no production rate limiting, device attestation, full dependency audit, tamper-proof logs or authenticated challenge issuance (someone who knows a lab device ID can replace its outstanding challenge). Do not deploy. Approved financing integration requires separate provider eligibility and real-device acceptance.
