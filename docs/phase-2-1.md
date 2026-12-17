# Phase 2.1 — Android build readiness (partial)

Scope: local simulation companion only. No actual device management, OEM credentials, real customer information, production deployment or distributable release variant.

## Pinned build profile

- JDK 17 (this project's reproducibility choice, not a claim that JDK 21 is incompatible).
- Gradle 8.9; Android Gradle Plugin 8.7.3; Kotlin plugin 2.1.21 (existing versions preserved).
- Android SDK platform 35; Build Tools 34.0.0 (now explicit); platform-tools; Android 7.0 minimum.
- Official compatibility table: https://developer.android.com/build/releases/agp-8-7-0-release-notes
- Android Studio/SDK: https://developer.android.com/studio
- Gradle: https://gradle.org/releases/ (use official 8.9 distribution and verify published checksum).

## Windows or Linux/macOS CLI

Install a JDK 17 and Gradle 8.9 from trusted official sources. Use Android Studio SDK Manager to install Android SDK Platform 35, Android SDK Build-Tools 34.0.0 (show package details), and Android SDK Platform-Tools. Accept the SDK licenses through the official installer. In the project root, set JAVA_HOME to your JDK 17 directory, ANDROID_HOME to the SDK directory, and add the JDK bin and Gradle bin to PATH. If ANDROID_SDK_ROOT is set, it must match ANDROID_HOME. For the CLI harness, move any android/local.properties aside before building; it may contain an overriding SDK location. The harness never modifies it. For the ordinary Android Studio route, local.properties is normal and can remain in place.

PowerShell example (replace the paths with your own installed paths):

```powershell
$env:JAVA_HOME = 'C:\path\to\jdk-17'
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
$env:Path = "$env:JAVA_HOME\bin;C:\path\to\gradle-8.9\bin;$env:Path"
python android_build.py
python android_build.py --build
```

Linux/macOS equivalent:

```sh
export JAVA_HOME=/path/to/jdk-17
export ANDROID_HOME=/path/to/android-sdk
export PATH="$JAVA_HOME/bin:/path/to/gradle-8.9/bin:$PATH"
python3 android_build.py
python3 android_build.py --build
```

The first command only checks tools. The second refuses to proceed unless every check passes; it runs `:app:clean :app:lintDebug :app:assembleDebug`. Build dependencies must be resolvable. No automatic downloads, installs or ADB commands are performed by the harness. A successful build must produce `android/app/build/outputs/apk/debug/app-debug.apk`, a valid ZIP containing manifest and dex entries, and pass official `apksigner verify --verbose`. These checks do not prove runtime behavior or security certification. Android Studio can alternatively open the `android/` folder and use the same version profile; no Gradle wrapper binary is included. Do not turn off lint to get a passing result.

## Results in this environment

- Java 21.0.12.1 available; JDK 17 not installed.
- Gradle, Android SDK and adb not found on PATH/configured SDK path.
- Attempted HEAD requests to services.gradle.org and dl.google.com failed DNS resolution. No SDK/Gradle downloaded, and no build executed because preflight blocked it.
- 92 existing Python tests + 9 new harness tests = 101 passed; standalone Kotlin checks 9 + 3 passed. The harness tests use fixture files and mocked tool output, not a real SDK or APK.
- No APK artifact, lint output, emulator run or physical acceptance. Windows CLI steps are documented but not executed in this Linux environment. APK verification is a pending gate, not a completed milestone.

## Phase 2.2 acceptance (only after successful build)

Use your own test emulator or authorised test phone; keep the lab server on localhost and use the existing README's temporary USB port forwarding procedure. Use dummy data. Verify camera permission denial, QR scanning/paste, consent, token expiry, simulated status refresh, renewal, disconnect, process restart, device rotation, and uninstall. Normal OS access must remain unchanged throughout. Remove the temporary forwarding when done. Record build output, SDK versions and test results; never include tokens/passwords or real borrower details. No live OEM integration or deployment.
