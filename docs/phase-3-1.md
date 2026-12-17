# Phase 3.1 — Debug APK build gate (blocked)

The existing Android companion remains a simulation-only, voluntary, uninstallable local lab. No real device control, OEM credentials, or deployment. Native source and backend behavior are unchanged.

## Evidence from this environment
- JDK 21 found; pinned lab profile requires JDK 17.
- Gradle 8.9, Android SDK and platform tools not available. Download hosts services.gradle.org and dl.google.com failed DNS resolution.
- `python android_build.py --build` exited 2 at preflight; no Gradle build or APK.
- `python apk_evidence.py` exited 2 without evidence.
- 203 Python tests passed (197 existing + 6 new verifier tests). Nine standalone Kotlin QR checks and three identity checks passed. These are not Android compilation or instrumentation tests.
- Workflow YAML parsed and manual-only trigger/read-only permissions checked. Workflow not executed on GitHub.

## Manual CI alternative
1. Extract the complete archive, including hidden `.github` directory, into an empty private GitHub repository you own. Do not commit databases, customer records, credentials, or generated APKs. Commit the source and workflow to the default branch.
2. Enable GitHub Actions if required. Open Actions → Android lab debug APK → Run workflow → choose your branch → Run workflow. This job is manual-only and uses read-only repository permissions.
3. Runner sets up JDK 17, Android SDK 35, Build Tools 34.0.0, platform-tools and Gradle 8.9. The build script runs clean, lintDebug and assembleDebug, then archive and signature validation. The second script checks package ID, debug flag, min/target SDK, and writes SHA-256/size evidence. Failed steps block upload.
4. Only after a green job, download the `emi-locker-lab-debug` artifact (seven-day retention). It contains app-debug.apk and android-build-evidence.json. Compare SHA-256 of the APK to the report (Windows PowerShell: `Get-FileHash .\app-debug.apk -Algorithm SHA256`). The APK is a debug build, not a production release. No install or deploy is performed by CI.
5. If CI fails, inspect the failing step and preserve logs. A green build still does not verify camera, Keystore or device lifecycle. Use the Phase 2.2 checklist on a consenting lab device before advancing the physical acceptance gate.

The workflow uses version-tagged third-party actions, not audited immutable SHA pins; review/pin them before production use. The workflow needs internet access and available hosted runners. SDK license and dependency installation must succeed. No cloud account or repository has been modified by this phase.

## Local alternative
Install JDK 17, Gradle 8.9, Android SDK platform 35, Build Tools 34.0.0 and platform-tools via official tools. Set JAVA_HOME and ANDROID_HOME consistently. From repository root run `python android_build.py --build` then `python apk_evidence.py`. See Phase 2.1 for detailed setup. The second script verifies the built artifact, not its source provenance or whether lint ran; use the full CI sequence for those checks.

References: https://developer.android.com/build/releases/agp-8-7-0-release-notes ; https://github.com/android-actions/setup-android ; https://github.com/gradle/actions

Gate status: APK BUILD BLOCKED / PHYSICAL ACCEPTANCE NOT RUN / OEM AUTHORIZATION NOT VERIFIED. Do not advance to production.
