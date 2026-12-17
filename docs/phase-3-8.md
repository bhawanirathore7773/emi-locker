# Phase 3.8 — Final local acceptance and production blockers

## Decision: PRODUCTION_BLOCKED
Local simulation preparation is complete for the planned Phase 3 audit. This is not a production release, actual financing device provisioning, or an independently verified security certification. No deployment, real phone restriction, live payment, or OEM connection occurred. Existing Android source and API routes were not changed in this phase.

## Verified in this phase
- Extracted the previous Phase 3.7 source archive and reran all 259 Python tests successfully.
- Added a read-only consolidated release report and six regression tests; all 265 Python tests passed.
- Recompiled and ran standalone Kotlin QR (9), identity (3) and support presentation (12) checks. All 24 passed. These do not compile Android-specific source or test Keystore/camera behavior.
- Android build preflight detected JDK 21, no Gradle 8.9, and no configured SDK/platform/build tools. No APK was compiled or verified.
- No physical tests were run (18 checks outstanding). No actual OEM acceptance evidence (10 worksheet checks outstanding).
- `python release_readiness.py` emits a read-only JSON inventory and returns exit code 2, including if build tools are present. This script is a local checklist, not an enforcement control for another deployment system.

## Mandatory external evidence
All nine categories in `phase-3-8-readiness.json` are NOT_VERIFIED: actual APK, physical acceptance, OEM authorization, live payment and customer mapping, PostgreSQL migration, production transport and identity, encrypted backups, current dependency vulnerability review, and independent security/privacy/compliance review.

## Practical next steps (not more simulation milestones)
1. Use the Android Studio build environment or the existing manual debug workflow in a private repository as described in `phase-3-1.md`. Build the unmodified debug-only lab, then retain the actual APK and build evidence. The workflow has not been executed here.
2. Verify the artifact and run the 18 checks from `phase-2-2.md` and `phase-3-2.md` on an explicitly authorized test phone. The app is removable and simulates status without controlling the OS.
3. Separately obtain written OEM financing authorization and independent acceptance, including consumer disclosure, essential access, restoration, permanent release and privacy. A local QR, feature flag, or test worksheet is not authorization.
4. Do not deploy the local lab or use real borrower data. Replace the prototype infrastructure with independently reviewed production components before a release decision.

## Reproduce local checks
In an isolated environment install `requirements.txt`, then run `python -m unittest discover -q`. Run `python release_readiness.py` to inspect the blockers. Expected exit code is 2. Read `README.md` for local-only startup. No runtime database, build artifact, private keys, test data or secrets are bundled.
