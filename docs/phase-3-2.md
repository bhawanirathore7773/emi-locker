# Phase 3.2 — Physical device acceptance: blocked

The Phase 3.1 source was retained. No APK, CI run, emulator or physical phone was available. Local preflight detected JDK 21, missing JDK 17, Gradle and Android SDK. No physical check was run. No deployment or system-level device management.

## New acceptance evidence consistency check

After obtaining a successful build from your own trusted GitHub Actions run, extract `app-debug.apk` and `android-build-evidence.json` into a private local directory. Verify the workflow result, source revision and signature independently before installing. The new tool checks the SHA-256, byte length, archive entry names and claimed report fields; it is not a signature verifier, APK safety scanner or proof of CI origin. A fabricated APK/report pair can pass consistency checks. Never install an untrusted artifact.

From the project root (Python 3.11+):

```sh
python acceptance_bundle.py --apk app-debug.apk --evidence android-build-evidence.json --prepare device-results.json
```

All 18 device checks and all three build gates remain NOT_RUN. Record PASS only after observing the corresponding results, following `docs/phase-2-2.md`. Use an authorised spare phone, synthetic data and the local simulation only. The app must remain normally uninstallable. Retain the independent build/lint/signature logs.

```sh
python acceptance_bundle.py --apk app-debug.apk --evidence android-build-evidence.json --evaluate device-results.json
```

Exit 0 means operator-reported complete only, 2 incomplete, 1 rejected input. No result certifies production readiness, a physical test or real device control. The tool does not connect to a phone. Worksheets cannot be silently overwritten by --prepare.

## Results

214 Python tests passed (203 previous + 11 new consistency checks). The new tests use synthetic ZIP fixtures, not compiled APKs. Actual physical tests: 0/18. Actual APK compilation: blocked. Standalone Kotlin QR and identity checks are not Android compilation. OEM approval remains outstanding.
